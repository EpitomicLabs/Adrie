"""Accounts of news outlets whose own uploads may carry their own text (operator, 2026-12-28).

Exact handles per platform, never a guess from the name: "kompastv.fans" borrows an outlet's
name, and "merdekacom" is the outlet on TikTok and someone else on YouTube.
"""

# ponytail: a hand-kept list from the accounts past searches found, checked on the outlets' pages;
# a platform's verified badge could replace it once the searches read one.
_TIKTOK = """
antara_tv antaranews bbcnewsindonesia beritasatuofficial btvidofficial buser.sctv cnnindonesia
detikcom idntimes inilahcom jawaposofficial katadatacoid kompascom kompastv.indonesia kumparan
liputan6 medcom_id media_indonesia merdekacom metro_tv ntvnews.id officialinews officialokezone
pikiranrakyat radioelshinta republikaonline sctv_ sindonews suaradotcom tribunnews tvoneofficial
"""
_YOUTUBE = """
antaranews antaratv banjarmasinpostnewsvideo bbcnewsindonesia beritasatuchannel buletininews
cnbc_id cnnidofficial detikcom kompascom kompascomreport kompastv kompastvjawatimur
kompastvjember kumparan liputan6_news mdtvnewsofficial merdekadotcom metrotvnews
nusantaratvofficial officialinews officialokezone officialsindonews seputarinews suaradotcom
tribun_jatim tribunbanten tribunbekasiofficial tribunjakarta tribunjatengofficial tribunjogjaofc
tribunkaltimofficial tribunlampungnewsvideo tribunmataraman tribunmedantv tribunnews
tribunnewsbogorvideo tribunnewssurya tribunsingkawang1 tribunsumselvideo tvonenews
wartakotaproduction
"""
_X = """
antaranews beritasatu btvidofficial cnnindonesia detikcom inilahdotcom jawapos kompascom kumparan
mediaindonesia metro_tv narasinewsroom officialinews_ pikiran_rakyat radioelshinta sindonews
suaradotcom tvonenews tvrinasional vivacoid
"""
# One account serves both.
_INSTAGRAM = """
beritasatu detikcom jawapos kumparancom liputan6sctv narasinewsroom ntvnews.id republikaonline
"""
NEWSROOMS = {
    "tiktok": frozenset(_TIKTOK.split()),
    "youtube": frozenset(_YOUTUBE.split()),
    "x": frozenset(_X.split()),
    "instagram": frozenset(_INSTAGRAM.split()),
    "threads": frozenset(_INSTAGRAM.split()),
}


def is_newsroom(platform: str, handle: str) -> bool:
    return handle.lstrip("@").lower() in NEWSROOMS.get(platform, frozenset())
