// Generated from packages/presentations/fireship-walkthrough/src/scripts/fireship-walkthrough.mts. Edit that source, then run pnpm skills:build.
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { mkdir, mkdtemp, rename, rm, writeFile } from 'node:fs/promises';
import { assertEvidence, citationHtml, escapeHtml, finishArtifact, option, outputDirectory, parseArgs, readJson, renderShell, resolveEvidence, run, validateContext, writeJson, } from '../runtime/scripts/core.mjs';
import { withFileLock } from '../runtime/scripts/dependencies.mjs';
import { list, message, present, record, strings, text } from '../runtime/scripts/values.mjs';
export function prepareStoryboard(context, content) {
    const board = record(content, 'storyboard');
    if (board.schemaVersion !== 1)
        throw Error('Expected storyboard schemaVersion 1');
    const title = text(board.title, 'title').trim();
    const shots = list(board.shots, 'shots').map(item => {
        const shot = record(item, 'shot');
        assertEvidence(context, shot.evidence);
        const cues = strings(shot.cues, 'spoken cues');
        const heading = text(shot.title, 'shot title').trim();
        if (!heading || !cues.length || cues.some(cue => !cue.trim() || cue.includes('\n') || cue.includes('-->')))
            throw Error('Each shot needs a title and single-line spoken cues');
        const first = resolveEvidence(context, present(shot.evidence[0]));
        let code = [];
        if (shot.kind === 'code') {
            const [start, end] = list(shot.lines, 'source lines');
            if (typeof start !== 'number' || typeof end !== 'number' || !Number.isInteger(start) || !Number.isInteger(end) ||
                start < first.startLine || end > first.endLine || end < start || end - start >= 5)
                throw Error('Select one to five lines inside the first evidence reference');
            code = first.text.split('\n').slice(start - first.startLine, end - first.startLine + 1);
        }
        return { ...shot, title: heading, cues, code, evidence: shot.evidence, file: first.path };
    });
    if (!title || !shots.length)
        throw Error('A storyboard needs a title and shots');
    return { title, revision: context.source.head, shots };
}
export function renderTranscript(context, board) {
    const snapshots = new Map();
    const sections = board.shots.map(shot => {
        const links = shot.evidence.map(id => {
            const ref = resolveEvidence(context, id);
            if (ref.url)
                return citationHtml(context, [id]);
            const anchor = 'source-' + encodeURIComponent(id);
            const label = escapeHtml(ref.path + ':' + ref.startLine + '–' + ref.endLine);
            snapshots.set(id, '<section id="' + anchor + '"><h3>' + label + '</h3><pre>' +
                escapeHtml(ref.text) + '</pre></section>');
            return '<a href="#' + anchor + '">' + label + '</a>';
        });
        return '<section><h2>' + escapeHtml(shot.title) + '</h2><p>' + escapeHtml(shot.cues.join(' ')) +
            '</p><p>' + links.join(' · ') + '</p></section>';
    });
    const body = '<main><h1>' + escapeHtml(board.title) + '</h1><p>Source revision <code>' +
        escapeHtml(board.revision) + '</code></p>' + sections.join('\n') +
        (snapshots.size ? '<h2>Local source snapshots</h2>' + [...snapshots.values()].join('\n') : '') + '</main>';
    return renderShell({ title: board.title, body,
        css: 'main{max-width:52rem;margin:auto;padding:2rem 1rem;overflow-wrap:anywhere}section{margin-block:2rem}' });
}
export async function main(args = process.argv.slice(2)) {
    const { positional, options } = parseArgs(args);
    if (positional[0] !== 'render')
        throw Error('Use render --context FILE --content STORYBOARD --root DIR');
    const contentFile = path.resolve(present(option(options, 'content'), '--content'));
    const context = validateContext(await readJson(present(option(options, 'context'), '--context')));
    const board = prepareStoryboard(context, await readJson(contentFile));
    const skill = 'fireship-walkthrough';
    const dir = outputDirectory(option(options, 'root') || process.cwd(), context.target, skill);
    const worker = fileURLToPath(new URL('./render.py', import.meta.url));
    const python = option(options, 'python');
    await mkdir(dir, { recursive: true });
    await withFileLock(path.join(dir, '.render.lock'), async () => {
        const stage = await mkdtemp(path.join(dir, '.render-'));
        try {
            await writeJson(path.join(stage, 'board.json'), board);
            const workerArgs = [worker, stage, path.dirname(contentFile)];
            await run(python || 'uv', python ? workerArgs : ['run', '--script', ...workerArgs], { timeout: 1_800_000 });
            await writeFile(path.join(stage, 'transcript.html'), renderTranscript(context, board));
            const outputs = ['walkthrough.mp4', 'captions.vtt', 'poster.jpg', 'transcript.html'];
            for (const name of outputs)
                await rename(path.join(stage, name), path.join(dir, name));
            await finishArtifact({ dir, skill, context, outputs, summary: board.title, markdown: 'Narrated by Kokoro-82M (Bella). The MP4 includes English subtitles.' });
        }
        catch (error) {
            await finishArtifact({ dir, skill, context, outputs: [], status: 'failed', summary: board.title, limitations: [message(error)] });
            throw error;
        }
        finally {
            await rm(stage, { recursive: true, force: true });
        }
    });
    console.log(dir);
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url))
    main().catch((error) => { console.error(message(error)); process.exitCode = 1; });
