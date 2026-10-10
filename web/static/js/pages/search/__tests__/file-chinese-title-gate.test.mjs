import { test } from 'node:test';
import assert from 'node:assert/strict';
import { register } from 'node:module';

globalThis.window = globalThis;
register(new URL('./alias-loader.mjs', import.meta.url), import.meta.url);
await import('../file.js');
const { searchStateResultCard } = await import('../state/result-card.js');

// 來源檔名中文提取已停用：檔名帶不帶中文、候選女優是誰，都不再擋翻譯鈕
test('file_chinese_title_never_gates_translate', () => {
    for (const [filename, number, actor] of [
        ['ABC-123 司馬南宮上官.mp4', 'ABC-123', '司馬南宮上官'],
        ['三上悠亜-SSIS-001.mp4', 'SSIS-001', '三上悠亜'],
    ]) {
        const file = { filename, number, searchResults: [] };
        const state = {
            ...searchStateResultCard(), listMode: 'file', fileList: [file], currentFileIndex: 0, currentIndex: 0,
            appConfig: { translate: { enabled: true } }, hasJapanese: () => true,
            isBatchTranslating: () => false, current: () => file.searchResults[state.currentIndex] || { title: 'テスト' },
        };
        assert.equal(state.chineseTitle(), null);
        assert.equal(!!state.canTranslate(), true);
        file.searchResults = [{ title: 'テスト', actors: [actor] }, { title: 'テスト', actors: [] }];
        assert.equal(!!state.canTranslate(), true);
        state.currentIndex = 1;
        assert.equal(!!state.canTranslate(), true);
    }
});
