// VS Code extension test entry point, invoked only inside the temporary test host.
const vscode = require('vscode');
const fs = require('node:fs');
const path = require('node:path');
const { performance } = require('node:perf_hooks');
const { setTimeout: delay } = require('node:timers/promises');
const env = process.env;
const results = JSON.parse(env.PREVIEW_METADATA);
const files = env.PREVIEW_FILES;
const persist = () => fs.writeFileSync(env.PREVIEW_OUT, JSON.stringify(results, null, 2) + '\n');
const command = (id, ...args) => vscode.commands.executeCommand(id, ...args);
const append = i => `\n\nEdit ${i}.`;
const elapsed = start => Number((performance.now() - start).toFixed(3));

async function renderer(name, sample) {
    let text = fs.readFileSync(path.join(files, name + '.md'), 'utf8');
    for (let i = -1; i < 3; i++) {
        if (i >= 0) text += append(i);
        const start = performance.now();
        const html = await command('markdown.api.render', text);
        const ms = elapsed(start);
        if (!html.includes(i < 0 ? 'Corpus end.' : `Edit ${i}.`)) throw Error('Bad HTML: ' + name);
        sample.push({stage: i < 0 ? 'first' : 'edit', ms, htmlBytes: Buffer.byteLength(html)});
    }
}

// Executed inside the actual preview iframe. Resource success requires the local images
// and drawn diagram geometry, not the built-in extension's HTML placeholders.
function observe({marker, name}) {
    const body = document.querySelector('.markdown-body');
    if (!body) return null;
    let last = body.lastElementChild;
    while (last && !last.textContent.trim()) last = last.previousElementSibling;
    const tail = last?.textContent.trim();
    const heading = body.querySelector('h1')?.textContent.trim();
    if (!tail?.endsWith(marker) || (name !== 'readme' && heading !== name.replace('first-short','short'))) return null;
    const images = [...body.querySelectorAll('img')].filter(x => x.complete && x.naturalWidth > 0).length;
    const diagrams = [...body.querySelectorAll('.mermaid svg[aria-roledescription^="flowchart"]')].filter(
        x => x.querySelector('.node') && x.getBoundingClientRect().width > 0).length;
    const rows = name === 'tables' || name === 'readme' ? body.querySelectorAll('tr').length : 0;
    const ready = images >= ({images: 16, readme: 1}[name] ?? 0)
        && diagrams >= ({'one-diagram': 1, 'ten-diagrams': 10}[name] ?? 0)
        && rows >= ({tables: 513, readme: 13}[name] ?? 0);
    return {ready, images, diagrams, rows};
}

async function untilMounted(page, name, marker, start) {
    let textMs, observed;
    while (elapsed(start) < 15000) {
        for (const frame of page.frames().filter(f => f.url().includes('webview'))) {
            try {
                observed = await frame.evaluate(observe, {marker, name});
            } catch (e) {
                if (/detached|destroyed|Cannot find context/i.test(e.message)) continue;
                throw e;
            }
            if (observed) {
                textMs ??= elapsed(start);
                if (observed.ready) return {textMs, readyMs: elapsed(start), ...observed};
            }
        }
        await delay(10);
    }
    for (const frame of page.frames()) {
        console.log('diagnostic', frame.url(), await frame.evaluate(() => ({
            body: document.querySelector('.markdown-body')?.outerHTML.slice(-1200),
            diagram: document.querySelector('.mermaid')?.outerHTML.slice(0,800),
            headings: [...document.querySelectorAll('h1')].map(x => x.textContent).slice(0,2),
        })).catch(String));
    }
    throw Error(`No ready preview: ${name} ${marker}: ${JSON.stringify(observed)}`);
}

async function mounted(page, name, sample) {
    const uri = vscode.Uri.file(path.join(files, name + '.md'));
    let start = performance.now();
    const doc = await vscode.workspace.openTextDocument(uri);
    const editor = await vscode.window.showTextDocument(doc, {viewColumn:vscode.ViewColumn.One, preview:false});
    await command('markdown.showLockedPreviewToSide', uri);
    sample.push({stage:'first', ...await untilMounted(page, name, 'Corpus end.', start)});
    for (let i = 0; i < 3; i++) {
        const pos = doc.positionAt(doc.getText().length);
        start = performance.now();
        if (!await editor.edit(builder => builder.insert(pos, append(i)))) throw Error('Edit failed');
        const ackMs = elapsed(start);
        sample.push({stage:'edit', ackMs, ...await untilMounted(page, name, `Edit ${i}.`, start)});
    }
    await doc.save(); // Only modifies the trial's throwaway fixture copy.
    await command('workbench.action.closeAllEditors');
}

exports.run = async () => {
    results.runtime = process.versions;
    results.builtin = Object.fromEntries(['markdown-language-features','mermaid-markdown-features','markdown-math']
        .map(name => [name, vscode.extensions.getExtension('vscode.' + name)?.packageJSON.version]));
    results.samples = {};
    results.complete = false;
    persist();
    let page;
    if (results.mode === 'desktop') {
        const port = fs.readFileSync(path.join(env.PREVIEW_PROFILE, 'DevToolsActivePort'), 'utf8').split('\n')[0];
        const pw = require(env.PREVIEW_PLAYWRIGHT);
        const browser = await pw.chromium.connectOverCDP('http://127.0.0.1:' + port);
        page = browser.contexts()[0].pages().find(p => p.url().includes('workbench'));
        if (!page) throw Error('Test workbench missing');
        results.viewport = await page.evaluate(() => [innerWidth,innerHeight,devicePixelRatio]);
        results.playwright = require(path.join(env.PREVIEW_PLAYWRIGHT,'package.json')).version;
    }
    await delay(1000); // Workbench launched; no document or preview opened yet.
    const names = Object.keys(results.fixtures);
    const offset = (results.trial * 4) % names.length;
    for (const name of ['first-short', ...names.slice(offset), ...names.slice(0,offset)]) {
        const sample = results.samples[name] = [];
        if (page) await mounted(page, name, sample);
        else await renderer(name, sample);
        persist();
        console.log('preview-bench', results.mode, results.trial, name, JSON.stringify(sample));
    }
    results.complete = true;
    persist();
};
