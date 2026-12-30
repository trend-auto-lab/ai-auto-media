# AI Auto Media

`trend-auto-lab/ai-auto-media` は、Googleニュースのエンタメ、テレビ、配信、SNSのRSS見出しから日本語の記事と動画台本を生成する個人用プロジェクトです。

## GitHub Actions

- **Blogger draft test (manual)** は既定で固定文の接続テスト用下書きを作成します。テスト成功後は `smoke_test` をオフにすると、Geminiで生成した記事を下書き保存します。
- **Daily trend draft** は毎朝7時13分（日本時間、実行時刻は前後します）にニュース候補を収集して Actions の成果物に保存します。Geminiキーがある場合は記事と台本を生成し、記事をBloggerの下書きに保存します。
- Bloggerへの書き込みは下書きとして実行します。モデルが参照するのはRSS見出しです。公開前に公式資料や原典で内容を確認してください。

## 設定

Actions 変数 `BLOGGER_BLOG_ID` に個人ブログのIDを設定します。`BLOGGER_CLIENT_ID`、`BLOGGER_CLIENT_SECRET`、`BLOGGER_REFRESH_TOKEN` は Actions Secrets に登録します。Google Cloudでは Blogger API を有効にし、対象ブログの管理者が Blogger スコープの OAuth アクセスに同意します。

AI生成には無料枠の Gemini プロジェクトの `GEMINI_API_KEY` を Actions Secrets に登録します。無料枠で利用できるモデルを使ってください。キー未登録でも候補収集は動作します。
