# 唐津 200m確認マップ

Googleマップ（航空写真）をタップすると、その地点を中心に**半径200mの円**を描くWebページです。
円の中の家を目で数えて、空気銃を使えるかを確認するための補助ツールです。

- `index.html` … ページ本体
- `config.js` … Google Maps APIキーを書く場所（空でもよい）
- `zones.kml` … 狩猟マップの区域（Googleマイマップで作って置く。無ければ自動抽出の参考区域を使う）
- `data/huntmap.geojson` … 県の狩猟マップ画像から自動で切り出した区域（位置ずれあり・参考）

## 1. APIキーを取る（無料枠内で使えます）

1. https://console.cloud.google.com/ でプロジェクトを作る（請求先アカウントの登録が必要。無料枠を超えなければ請求されません）
2. 「APIとサービス」→「ライブラリ」→ **Maps JavaScript API** を有効にする
3. 「認証情報」→「認証情報を作成」→「APIキー」
4. 作ったキーの編集画面で
   - アプリケーションの制限：**ウェブサイト** → `https://yagianbiz-sudo.github.io/*` を追加
   - APIの制限：**Maps JavaScript API** だけにする
5. 心配なら「割り当て」で1日の上限回数を小さくしておく

キーは `config.js` に貼るか、ページを初めて開いたときの入力欄に貼ります（入力欄の場合はその端末にだけ保存）。

## 2. GitHub Pages で公開する

1. GitHubのリポジトリ → **Settings** → **Pages**
2. Source：**Deploy from a branch**
3. Branch：`claude/fervent-rubin-pdjnqn`、フォルダ：`/ (root)` → Save
4. 数分後に https://yagianbiz-sudo.github.io/seisan/karatsu-zone/ で開ける

## 3. 狩猟マップの区域を入れる（任意）

1. https://www.google.com/mymaps で新しい地図を作る
2. 県のPDFを見ながら「線を引く」→「シェイプを追加」で区域をなぞる
   - 名前に「鳥獣保護区」を含めるとピンク、それ以外は青（特定猟具使用禁止区域）で表示
3. メニュー「︙」→「KML/KMZ にエクスポート」→「KMZではなくKMLにエクスポート」にチェック
4. ファイル名を `zones.kml` にして、このフォルダに置く（GitHubの画面からアップロードできます）

## 注意

- 建物の数は自動では数えません。航空写真を見て目で数えてください。
- 区域表示は参考です。最終確認は県の告示と現地で行ってください。
