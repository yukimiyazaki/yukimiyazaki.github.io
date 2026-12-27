# Yuki Miyazaki · 研究者個人サイト

日英を切り替えられる GitHub Pages 用の静的サイトです。公開ファイルは [index.html](index.html) です。CSS、JavaScript、SVG、業績はすべて HTML 内に収めています。閲覧時のデータ取得や、サーバーでのビルドは不要です。

## researchmap の更新

researchmap から本人の全件を JSONL として書き出し、リポジトリの外に保存します。更新は手動の一括取り込みです。元のリポジトリには自動取得用の API や定期実行の設定はありません。以下は 2026 年 12 月 27 日版の例です。Python 3.9 以降の標準ライブラリだけを使用します。

```sh
python3 _src/build.py ~/Downloads/rm_researchers20261227.jsonl --date 2026-12-27
python3 _src/check.py ~/Downloads/rm_researchers20261227.jsonl
git diff --stat
git diff -- _src/public.json
```

1. 次回はファイル名と更新日を差し替えます。`--date` を省くと取り込み日の年月がフッターに反映されます。
2. 差分と件数を確認します。取り込みは追加と変更に加えて、非公開化や削除も反映します。部分的なエクスポートを使用すると、含まれていない業績が消えます。
3. `index.html` をブラウザで開き、日英切替、3テーマのリンク、全論文と筆頭著者の絞り込み、職歴、研究費を確認します。確認にはローカルで計測をブロックしたブラウザを利用できます。
4. 作業ブランチに `_src/public.json` と `index.html` を一緒に記録します。紹介文や訳を変更した場合は、その編集元も含めます。公開ブランチへの反映はレビュー後に行います。

元の JSONL には公開対象外の情報が含まれる場合があります。Git やウェブには置かないでください。変換処理は本人の公開プロフィールを確認し、各業績で `display` が `disclosed` の項目から、表示に使うフィールドだけを抽出します。プロフィールの連絡先やプロフィール本文は取り込みません。新しい分類や ID の重複、代表論文の欠落、共同筆頭の著者順の不一致を検出した場合は生成前に停止します。

## デザインや紹介文だけを編集する場合

編集元を修正してから、リポジトリのルートで実行します。元の JSONL は不要です。この場合、最終更新日は保持されます。

```sh
python3 _src/build.py
python3 _src/check.py
```

| 編集内容 | ファイル |
| --- | --- |
| 氏名、日英の紹介文、ナビ、SEO、Person 構造化データ、GA4 | [site.html](_src/site.html) |
| 配色、書体、スマートフォン表示 | [site.css](_src/site.css) |
| 日英の切り替え、絞り込み、旧リンクの展開 | [site.js](_src/site.js) |
| 研究テーマの模式図とヘッダーの波形 | [figures.py](_src/figures.py) |
| 代表論文の DOI、表示順、日英の紹介文、研究テーマとの対応 | [selected.json](_src/selected.json) |
| 翻訳、学位、書誌の補足、共同筆頭、PubMed、公開 PDF、Code | [editorial.json](_src/editorial.json) |
| 公開業績の抽出と HTML の生成、検証 | [build.py](_src/build.py) / [check.py](_src/check.py) |

`index.html` と `_src/public.json` は生成物です。業績に修正がある場合は researchmap 側を直して取り込みます。日英の短い対訳にはテンプレートで `{{Research|研究}}` の形式を使います。所属や資格が変わった場合は、紹介文とメタデータ、JSON-LD の `worksFor`、`hasCredential` も見直してください。

## 代表論文の入れ替え

[selected.json](_src/selected.json) の配列を掲載したい順に並べます。3〜5件を指定でき、各項目には `doi`、英語の紹介文 `en`、日本語の紹介文 `ja` が必要です。DOI は `https://doi.org/` を除いた形で指定します。タイトルと著者は公開業績から取り出します。

研究テーマからリンクする3件に、それぞれ `"topic": "eeg"`、`"topic": "epidemiology"`、`"topic": "ai"` を1回ずつ指定します。このファイルは JSONL の取り込みでは上書きされません。

リンクの見出しは任意の `"link": ["英語", "日本語"]` で指定できます。論文を入れ替える際は、見出しも更新するか、`link` を削除して既定の「Related paper / 関連論文」に戻します。

## 業績の表示ルール

- 年別一覧は researchmap の掲載年月で整理します。巻号・ページと先行公開日は DOI ごとに補足できます。たとえば [International Psychogeriatrics の論文](https://pubmed.ncbi.nlm.nih.gov/40816947/) は2025年8月にオンライン公開され、[掲載号は2026年12月](https://api.crossref.org/works/10.1016/j.inpsyc.2025.100132)です。
- 筆頭・責任著者は登録された役割を参照します。共同筆頭は原著で確認した著者を `equal` に記載し、著者順を維持します。例は [Neural Networks の原著](https://www.sciencedirect.com/science/article/pii/S0893608023007037) です。研究費の役割も明示された場合だけ表示します。
- PubMed の補足 ID は DOI と一致するものを `pubmed` に入れます。[2018年の PLOS ONE 論文](https://pubmed.ncbi.nlm.nih.gov/29329351/) の PMID は `29329351` です。
- 公開 PDF はファイルを確認した PubMed Central の版付き ID を `pmc_pdf` に、研究コードは原著で公開先を確認した URL を `code` に登録します。新しいリンクの到達性は個別に確認します。
- 年月を含む旧版の情報や表記修正は表示時に反映します。[JMIR Medical Education の原題](https://mededu.jmir.org/2024/1/e63129) の `Evalution` は、既存サイトと同じく表示上は `Evaluation` としています。
- `check.py` はオフラインで再生成結果、公開 ID、本人名、DOI、旧アンカー、SEO、GA4 の設定数を検査します。外部サイトへの接続や Analytics へのイベント送信は行いません。
