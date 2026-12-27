"""Fail-closed Blogger draft uploader. Reads OAuth credentials from GitHub Secrets.
Does not ever publish a public post. Requires explicitly configured secrets.
"""
import datetime
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[1]
BLOG_ID = os.environ.get('BLOGGER_BLOG_ID', '').strip()
CID = os.environ.get('BLOGGER_CLIENT_ID', '').strip()
CSECRET = os.environ.get('BLOGGER_CLIENT_SECRET', '').strip()
RTOKEN = os.environ.get('BLOGGER_REFRESH_TOKEN', '').strip()


def request_json(url, *, method='GET', payload=None, bearer=None):
    headers = {'Accept': 'application/json', 'User-Agent': 'AutoMediaDraftUploader/1.0'}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode('utf-8')
        headers['Content-Type'] = 'application/json; charset=utf-8'
    if bearer:
        headers['Authorization'] = 'Bearer ' + bearer
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def main():
    missing = [name for name, value in {
        'BLOGGER_BLOG_ID': BLOG_ID, 'BLOGGER_CLIENT_ID': CID,
        'BLOGGER_CLIENT_SECRET': CSECRET, 'BLOGGER_REFRESH_TOKEN': RTOKEN
    }.items() if not value]
    if missing:
        raise SystemExit('Blogger draft not attempted; missing Secrets: ' + ', '.join(missing))
    if sys.argv[1:] == ['--smoke-test']:
        title = 'GitHub Actions → Blogger 接続テスト'
        html = '<p>GitHub Actionsからの下書き保存を確認するテスト投稿です。</p>'
    else:
        title, html = load_generated_article()
    upload_draft(title, html)


def load_generated_article():
    folder = ROOT / 'output' / datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d')
    metadata_file = folder / 'metadata.json'
    article_file = folder / 'article.html'
    if not (metadata_file.exists() and article_file.exists()):
        raise SystemExit('No generated article for today: Blogger draft skipped.')
    meta = json.loads(metadata_file.read_text(encoding='utf-8'))
    title = str(meta['title']).strip()
    html = article_file.read_text(encoding='utf-8')
    if not title or len(html) < 800 or not meta.get('source_urls'):
        raise SystemExit('Article incomplete: Blogger draft skipped.')
    return title, html


def upload_draft(title, html):
    # Token exchange: no token or secret printed.
    post_data = urllib.parse.urlencode({
        'client_id': CID, 'client_secret': CSECRET, 'refresh_token': RTOKEN,
        'grant_type': 'refresh_token'
    }).encode()
    req = urllib.request.Request('https://oauth2.googleapis.com/token', data=post_data,
                                 headers={'Content-Type': 'application/x-www-form-urlencoded'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            access_token = json.load(response)['access_token']
    except urllib.error.HTTPError as exc:
        try:
            code = json.load(exc).get('error')
        except (ValueError, AttributeError):
            code = None
        known_codes = ('invalid_grant', 'invalid_client', 'unauthorized_client', 'invalid_request')
        reason = code if code in known_codes else 'unknown_error'
        raise SystemExit(f'Google OAuth token exchange failed: HTTP {exc.code} ({reason}).') from None
    base = f'https://www.googleapis.com/blogger/v3/blogs/{urllib.parse.quote(BLOG_ID, safe="")}/posts'
    # Compare titles in existing drafts and published posts. Abort rather than duplicate when listing fails.
    for status in ('draft', 'live'):
        page_token = None
        for _ in range(20):
            query = {'status': status, 'view': 'ADMIN', 'maxResults': 100, 'fields': 'nextPageToken,items(title)'}
            if page_token:
                query['pageToken'] = page_token
            result = request_json(base + '?' + urllib.parse.urlencode(query), bearer=access_token)
            if any(item.get('title', '').strip() == title for item in result.get('items', [])):
                print('Title already exists: no duplicate draft created.')
                return
            page_token = result.get('nextPageToken')
            if not page_token:
                break
        else:
            raise SystemExit('Unable to finish duplicate check; no post created.')
    result = request_json(base + '?isDraft=true', method='POST',
                          payload={'kind': 'blogger#post', 'title': title, 'content': html},
                          bearer=access_token)
    if result.get('status', '').upper() != 'DRAFT':
        raise SystemExit('Unexpected Blogger post status; verify directly in Blogger.')
    print(f'Created Blogger draft. Post ID: {result["id"]}')

if __name__ == '__main__':
    try:
        main()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f'Blogger API HTTP {exc.code}; no secret values logged.')
