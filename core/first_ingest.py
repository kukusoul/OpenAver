"""首次入庫判定：純函式，無 I/O、無 DB。"""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class FirstIngest:
    scraper_cfg: dict
    on_done: Callable[[str], None]


def is_first_ingest_readonly(meta_source: str, existing_nfo_mtime) -> bool:
    return meta_source != 'nfo' and not (existing_nfo_mtime or 0) > 0


def is_first_ingest_sidecar(nfo_existed: bool, source_used: str, title_from_site) -> bool:
    return not nfo_existed and source_used not in ('db', 'nfo', '') and bool(title_from_site)


def pick_title(
    site_title: str,
    filename: str,
    number: str,
    actors: list,
    maker: str,
    scraper_cfg: dict,
) -> tuple:
    """來源檔名中文提取已停用：首次入庫一律用刮削原文當片名（翻譯由 on_done 之後補上）。"""
    return site_title, ''
