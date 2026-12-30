"""Editorially selected photographs whose reuse terms have been checked."""
from html import escape
from html.parser import HTMLParser
import re
from typing import NamedTuple


class Photo(NamedTuple):
    topic: str
    caption: str
    file: str
    thumbnail: str
    author: str
    license_name: str
    license_url: str


PHOTOS = (
    Photo(r'ウォーターボーイズ', '笠松運動公園屋内プール（作品の場面写真ではありません）',
          'Kasamatsu_swimming_pool.jpg', 'https://upload.wikimedia.org/wikipedia/commons/0/00/Kasamatsu_swimming_pool.jpg',
          'K.F.', 'CC BY-SA 3.0', 'https://creativecommons.org/licenses/by-sa/3.0/'),
    Photo(r'(?:NHK)?紅白(?:歌合戦|20[0-9]{2})', 'NHKホールの外観（参考写真）',
          'NHK-Hall_2016.jpg', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/11/NHK-Hall_2016.jpg/960px-NHK-Hall_2016.jpg',
          'Kakidai', 'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'),
    Photo(r'新しいカギ.*かくれんぼ|かくれんぼ.*新しいカギ', 'フジテレビ本社の外観（参考写真）',
          'Fuji_Television_Headquarters_Building_(54127450076).jpg',
          'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5c/Fuji_Television_Headquarters_Building_%2854127450076%29.jpg/500px-Fuji_Television_Headquarters_Building_%2854127450076%29.jpg',
          'Dick Thomas Johnson', 'CC BY 2.0', 'https://creativecommons.org/licenses/by/2.0/'),
    Photo(r'箱根駅伝', '2023年の箱根駅伝（過去大会の参考写真）',
          'Hakone_Ekiden_2023_(53081470714).jpg',
          'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d2/Hakone_Ekiden_2023_%2853081470714%29.jpg/960px-Hakone_Ekiden_2023_%2853081470714%29.jpg',
          'Dick Thomas Johnson', 'CC BY 2.0', 'https://creativecommons.org/licenses/by/2.0/'),
    Photo(r'結界師の一輪華', '雪の由岐神社（作品の場面写真ではありません）',
          'Yuji_jinja_shrine_20190114_01.jpg',
          'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/62/Yuji_jinja_shrine_20190114_01.jpg/960px-Yuji_jinja_shrine_20190114_01.jpg',
          'Hahifuheho', 'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/'),
)

TEXT_TAGS = {'h2', 'h3', 'h4', 'p', 'ul', 'ol', 'li', 'strong', 'b', 'em', 'i', 'br'}


class DraftHTML(HTMLParser):
    """Keep model output to text markup so it cannot embed unreviewed media."""

    def handle_starttag(self, tag, attrs):
        if tag not in TEXT_TAGS or attrs:
            raise ValueError('Only plain text markup is allowed in generated articles.')

    def handle_endtag(self, tag):
        if tag not in TEXT_TAGS:
            raise ValueError('Only plain text markup is allowed in generated articles.')


def validate_text_html(article):
    parser = DraftHTML()
    parser.feed(article)
    parser.close()


def figure_for(title):
    for photo in PHOTOS:
        if re.search(photo.topic, title):
            caption = escape(photo.caption)
            return (
                f'<figure><img src="{escape(photo.thumbnail)}" alt="{caption}" '
                'style="max-width:100%;height:auto;">'
                f'<figcaption>{caption}。写真：'
                f'<a href="https://commons.wikimedia.org/wiki/File:{escape(photo.file)}">'
                f'{escape(photo.author)} / Wikimedia Commons</a>、'
                f'<a href="{escape(photo.license_url)}">{escape(photo.license_name)}</a>。'
                '</figcaption></figure>\n'
            )
    return ''
