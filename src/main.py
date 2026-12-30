import os, json, html, pathlib, datetime, sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET
import urllib.error

from editorial_images import figure_for, validate_text_html
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
OUT.mkdir(exist_ok=True)
KEY = os.environ.get('GEMINI_API_KEY','')
MODEL = os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')
FEEDS = [
 'https://news.google.com/rss/search?q='+urllib.parse.quote('テレビ 番組 OR 音楽 OR 配信 when:1d')+'&hl=ja&gl=JP&ceid=JP:ja',
 'https://news.google.com/rss/search?q='+urllib.parse.quote('SNS 話題 OR 映画 OR エンタメ when:1d')+'&hl=ja&gl=JP&ceid=JP:ja'
]
items=[]
for url in FEEDS:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 AutoMediaBot/1.0'})
  with urllib.request.urlopen(req,timeout=20) as res:
   root=ET.fromstring(res.read())
  for x in root.findall('./channel/item')[:15]:
   title=(x.findtext('title') or '').strip()
   link=(x.findtext('link') or '').strip()
   if title and link and title not in [v['title'] for v in items]:
    items.append({'title': title,'link':link, 'published': x.findtext('pubDate') or ''})
 except Exception as e:
  print('RSS unavailable:',str(e)[:120])
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
if '--daily' in sys.argv[1:]:
    (OUT / 'news-candidates.json').write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    if not KEY or len(items) < 3:
        print(f'Collected {len(items)} candidates. AI draft requires a Gemini key and at least 3 candidates.')
        sys.exit(0)
if not KEY:
    raise SystemExit('GEMINI_API_KEY is not set.')
if len(items) < 3:
    raise SystemExit('Not enough trend candidates.')
prompt='''あなたは日本語のニュース解説編集者。エンタメ・テレビ・配信・SNSの候補から、同じ話題を扱う異なる情報源の見出しを優先して1件選ぶ。「何が起きた？」「なぜ話題？」「次にどこを確認すればいい？」を簡潔にまとめ、確認できない項目は確認待ちと書く。未確認の噂や個人への憶測、容姿や服装への反響だけの記事、ゴシップは対象外。番組・配信・イベントの公式発表や作品の公開情報など、読者が次に取れる行動があるテーマを優先する。対象がなければ {"skip":true} を返す。検索見出しのみから未確認の製品仕様・価格・発売日・性能を断定しない。情報源が見出しだけなのでニュース本文の事実を作らない。アフィリエイトリンクや実使用体験を偽装しない。記事は見出し由来の確認できる情報と、一般的な検討方法・比較観点を明確に分ける。投資・健康・政治・災害・犯罪・著作権問題の強い話題は選ばない。誇張やクリックベイトを避ける。出力はJSONオブジェクトのみ、キーは title, summary, article_html, video_script, source_urls, uncertainty_notes。article_htmlには属性のないh2/p/ul/li/strongなどの基本HTMLだけを使用し、画像・動画・リンクは入れない。少なくとも具体的な読者のチェックリストを含める。引用元URLは下記の候補からのみ使用。日本語で書く。\n候補:\n'''+json.dumps(items[:25],ensure_ascii=False)
body={'contents':[{'parts':[{'text':prompt}]}], 'generationConfig':{'responseMimeType':'application/json','temperature':0.35,'maxOutputTokens':4000}}
url='https://generativelanguage.googleapis.com/v1beta/models/'+MODEL+':generateContent'
req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','x-goog-api-key':KEY},method='POST')
try:
 with urllib.request.urlopen(req,timeout=90) as res: data=json.load(res)
except urllib.error.HTTPError as e:
 raise SystemExit('Gemini API error '+str(e.code)+': '+e.read().decode('utf-8','ignore')[:350])
text=data['candidates'][0]['content']['parts'][0]['text']
obj=json.loads(text)
if obj.get('skip') is True:
    print('No suitable news topic today.')
    sys.exit(0)
if not isinstance(obj.get('source_urls'),list) or not obj['source_urls'] or any(u not in [i['link'] for i in items] for u in obj['source_urls']):
 raise SystemExit('Source verification failed; output withheld.')
article=obj['article_html']
try:
 validate_text_html(article)
except ValueError as exc:
 raise SystemExit(str(exc)) from None
article = figure_for(obj['title']) + article
stamp=now.strftime('%Y-%m-%d')
folder=OUT/stamp
folder.mkdir(exist_ok=True)
(folder/'article.html').write_text('<h1>'+html.escape(obj['title'])+'</h1>\n'+article+'\n<h2>参照した見出し</h2><ul>'+''.join('<li><a href="'+html.escape(u,quote=True)+'" rel="nofollow noopener">'+html.escape(u)+'</a></li>' for u in obj['source_urls'])+'</ul><p>※出典記事の本文は自動確認できていません。購入や利用の前に公式情報を確認してください。</p>',encoding='utf-8')
(folder/'script.txt').write_text(obj['video_script'],encoding='utf-8')
(folder/'metadata.json').write_text(json.dumps({k:obj[k] for k in ('title','summary','source_urls','uncertainty_notes')},ensure_ascii=False,indent=2),encoding='utf-8')
print('Created draft artifacts:',stamp, obj['title'])
print('Article prepared for Blogger draft upload.')
