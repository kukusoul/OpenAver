"""test_models.py - Video model 新欄位 + merge policy 測試"""
import pytest

from core.scrapers.models import Video, summary_plain_text


# ============ 新欄位預設值 ============


def test_to_legacy_dict_new_keys():
    """to_legacy_dict() 包含新 key"""
    v = Video(
        number='TEST-001',
        director='山田',
        duration=119,
        label='S1',
        series='NTR',
        sample_images=['http://a.jpg'],
        preview_sample_images=['http://proxy/a.jpg'],
    )
    d = v.to_legacy_dict()
    assert d['director'] == '山田'
    assert d['duration'] == 119
    assert d['label'] == 'S1'
    assert d['series'] == 'NTR'
    assert d['sample_images'] == ['http://a.jpg']
    assert d['preview_sample_images'] == ['http://proxy/a.jpg']


# ============ Merge policy 測試 ============

def _make_video(**kwargs) -> Video:
    return Video(number='TEST-001', **kwargs)


def _run_merge(main: Video, backup: Video) -> Video:
    """模擬 scraper.py 中的 merge 邏輯（單輪）"""
    updates = {}
    if not main.title and backup.title:
        updates['title'] = backup.title
    if not main.maker and backup.maker:
        updates['maker'] = backup.maker
    if not main.date and backup.date:
        updates['date'] = backup.date
    if not main.actresses and backup.actresses:
        updates['actresses'] = backup.actresses
    if not main.cover_url and backup.cover_url:
        updates['cover_url'] = backup.cover_url
    if not main.tags and backup.tags:
        updates['tags'] = backup.tags
    # 新欄位 merge
    if not main.director and backup.director:
        updates['director'] = backup.director
    if main.duration is None and backup.duration is not None:
        updates['duration'] = backup.duration
    if not main.label and backup.label:
        updates['label'] = backup.label
    if not main.series and backup.series:
        updates['series'] = backup.series
    if not main.sample_images and backup.sample_images:
        updates['sample_images'] = backup.sample_images
    if updates:
        return main.model_copy(update=updates)
    return main


# ============ to_legacy_dict regression guard（US7 硬契約） ============


def test_to_legacy_dict_key_set_unchanged():
    """16 鍵固定集合（TASK-126-T2 新增 preview_sample_images）"""
    v = Video(number="TEST-001")
    expected_keys = {
        "number", "title", "actors", "date", "maker", "cover",
        "preview_cover_url", "tags", "source", "url", "director", "duration",
        "label", "series", "sample_images", "preview_sample_images",
    }
    assert set(v.to_legacy_dict().keys()) == expected_keys


# ============ 簡介：HTML 片段 → 純文字 ============


@pytest.mark.parametrize("raw, expected", [
    ("一行目<br>二行目", "一行目\n二行目"),
    ("A<br><br>B<BR />C<br/>D", "A\n\nB\nC\nD"),
    ("A<br><br><br><br>B", "A\n\nB"),
    ("<p>段落一</p><p>段落二</p>", "段落一\n段落二"),
    ('<span class="x">強調</span>と<b>太字</b>', "強調と太字"),
    ("Tom &amp; Jerry&nbsp;&lt;完&gt;", "Tom & Jerry <完>"),
    ("  前後空白 <br> 次の行  ", "前後空白\n次の行"),
    # 不是標籤的角括號內文、純文字，一個字都不能動
    ("<完全主観>で楽しむ", "<完全主観>で楽しむ"),
    ("3 < 5 かつ 5 > 3", "3 < 5 かつ 5 > 3"),
    ("R&D 部門の話", "R&D 部門の話"),
    ("改行あり\n\n\n  そのまま  ", "改行あり\n\n\n  そのまま  "),
    ("", ""),
])
def test_summary_plain_text(raw, expected):
    assert summary_plain_text(raw) == expected


def test_video_summary_is_stored_as_plain_text():
    """各來源都經 Video 建構：summary 在這一層就變純文字，後面的翻譯與 NFO 寫入拿到的都是乾淨的。"""
    v = Video(number='TEST-001', summary='前半<br><br>後半')
    assert v.summary == '前半\n\n後半'
    assert Video(number='TEST-001').summary == ''
