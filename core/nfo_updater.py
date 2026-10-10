"""
NFO 寫入原語：update_nfo_user_tags、parse_nfo、set_element_text
"""

import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional, Tuple

from core.logger import get_logger
from core.nfo_utils import sanitize_nfo_bytes
from core.path_utils import uri_to_local_fs_path

logger = get_logger(__name__)


def update_nfo_user_tags(nfo_path: str, user_tags: List[str]) -> bool:
    """
    Surgical update — 只改 <user_tag> 元素，保留 NFO 中所有其他內容。

    這避免了用 generate_nfo() 全量重寫 NFO 時清掉 <website>、
    <tag>中文字幕</tag>、sidecar 欄位等既有資料的問題。

    Args:
        nfo_path: NFO 檔案路徑（native FS path）
        user_tags: 完整的 user_tags 列表（取代現有所有 <user_tag> 元素）

    Returns:
        True 代表寫入成功，False 代表 NFO 不存在或解析失敗。
        stub 場景（NFO 不存在）：回傳 False，不建立空殼 NFO。
    """
    if not os.path.exists(nfo_path):
        return False
    try:
        raw = Path(nfo_path).read_bytes()
        raw = sanitize_nfo_bytes(raw)
        root = ET.fromstring(raw)
        # 移除所有現有 <user_tag>
        for old in list(root.findall("user_tag")):
            root.remove(old)
        # 新增 <user_tag>
        for tag in user_tags:
            elem = ET.SubElement(root, "user_tag")
            elem.text = tag
        tree = ET.ElementTree(root)
        # ET 不自動排版：新元素會擠在同一行、</movie> 被黏住。
        # indent 回 2 空格（對齊 generate_nfo 手排格式），再寫回。
        ET.indent(tree, space="  ")
        tree.write(nfo_path, encoding="utf-8", xml_declaration=True)
        return True
    except Exception as e:
        logger.warning("[update_nfo_user_tags] NFO 更新失敗: %s — %s", nfo_path, e)
        return False


def tag_nfo_candidates(
    local_video_path: str,
    db_nfo_uri: str = "",
    number: str = "",
    path_mappings: dict = None,
) -> List[str]:
    """供 POST /api/user-tags 用的 NFO 候選路徑（保序去重，不檢查存在）。

    背景：NFO 檔名不一定等於影片 stem——off 模式預設 `nfo_format={num}` 產出
    `{番號}.nfo`，只猜同 stem（舊行為）會 miss 導致 tag 靜默只進 DB。
    優先序：
    1. DB `videos.nfo_path`（URI→local；scanner 入庫時填，最權威）
    2. 影片同 stem `.nfo`（ext 模式命名，舊行為）
    3. 同目錄 `{number}.nfo`（off 模式預設產物）
    4. 同目錄唯一 `*.nfo`（exactly-one，「一份 NFO 服務全資料夾」擺法；
       非恰好一份時不猜，避免寫錯檔案）

    呼叫端依序試寫（`update_nfo_user_tags` 對不存在路徑回 False 無副作用），
    第一個回 True 即停。
    """
    candidates: List[str] = []

    def _push(p: str) -> None:
        if p and p not in candidates:
            candidates.append(p)

    # 1. DB nfo_path（存在才收：DB 指向已消失的路徑時直接跳過，
    # 避免把更新打到幽靈路徑；mock 相容由同 stem 候選保證）
    if db_nfo_uri:
        try:
            local = uri_to_local_fs_path(db_nfo_uri, path_mappings)
            if local and Path(local).is_file():
                _push(str(local))
        except Exception:
            logger.warning("[tag_nfo_candidates] DB nfo_path 解析失敗: %s", db_nfo_uri)

    try:
        video_p = Path(local_video_path)
    except Exception:
        return candidates
    parent = video_p.parent

    # 2. 同 stem（Path 操作不包 try：video_p 已成功建構，不會失敗）
    _push(str(video_p.with_suffix(".nfo")))

    # 3. {number}.nfo
    if number:
        _push(str(parent / f"{number}.nfo"))

    # 4. 同目錄唯一 *.nfo（大小寫兩種副檔名都掃）
    try:
        seen = set()
        lone: List[str] = []
        for pat in ("*.nfo", "*.NFO"):
            for p in parent.glob(pat):
                key = str(p)
                if key not in seen:
                    seen.add(key)
                    if p.is_file():
                        lone.append(key)
        if len(lone) == 1:
            _push(lone[0])
    except Exception as e:
        logger.warning("[tag_nfo_candidates] 同目錄 NFO 掃描失敗（忽略）: %s", e)

    return candidates


def parse_nfo(nfo_path: str) -> Tuple[Optional[ET.ElementTree], Optional[ET.Element]]:
    """解析 NFO 檔案"""
    try:
        raw = Path(nfo_path).read_bytes()
        raw = sanitize_nfo_bytes(raw)
        root = ET.fromstring(raw)
        tree = ET.ElementTree(root)
        return tree, root
    except Exception as e:
        logger.warning(f"NFO 解析失敗: {nfo_path} - {e}")
        return None, None


def set_element_text(root: ET.Element, tag: str, text: str, after_tag: str = None):
    """設定或新增元素文字"""
    elem = root.find(tag)
    if elem is not None:
        elem.text = text
    else:
        new_elem = ET.Element(tag)
        new_elem.text = text
        if after_tag:
            for i, child in enumerate(root):
                if child.tag == after_tag:
                    root.insert(i + 1, new_elem)
                    return
        root.append(new_elem)
