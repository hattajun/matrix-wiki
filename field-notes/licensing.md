---
title: "ライセンス (調査メモ)"
kind: field-notes
verified_on: "2026-12-01 時点の GitHub リポジトリ情報と各 README の記載"
---

# ライセンス

GitHub API のリポジトリ情報 (`license.spdx_id`) と、各リポジトリの README・ライセンスファイルを 2026-12-01 に確認した結果。
**法的な判断ではない。** 再配布や改変を伴う利用は、法務部門か弁護士に確認すること。

## 各コンポーネント (確認済み)

| 対象 | リポジトリ | ライセンス |
|---|---|---|
| Synapse (サーバ) | <https://github.com/element-hq/synapse> | AGPL v3 以降、または Element の有償商用ライセンス (二択) |
| Element Web (クライアント) | <https://github.com/element-hq/element-web> | AGPL v3 以降、GPL v3 以降、または有償商用ライセンス (三択) |
| Element Desktop | <https://github.com/element-hq/element-desktop> | AGPL-3.0 |
| Element X Android | <https://github.com/element-hq/element-x-android> | AGPL-3.0 |
| Matrix Authentication Service | <https://github.com/element-hq/matrix-authentication-service> | AGPL-3.0 |
| ESS Community (Helm チャート) | <https://github.com/element-hq/ess-helm> | AGPL-3.0 |
| matrix-js-sdk | <https://github.com/matrix-org/matrix-js-sdk> | Apache-2.0 |
| Matrix 仕様 | <https://github.com/matrix-org/matrix-spec> | Apache-2.0 |
| Hookshot (Webhook などのブリッジ) | <https://github.com/matrix-org/matrix-hookshot> | Apache-2.0 |
| matrix-bot-sdk | <https://github.com/turt2live/matrix-bot-sdk> | MIT |
| hubot-matrix | npm `hubot-matrix` 2.0.1 | MIT |

- Synapse v1.166.0 のリポジトリには `LICENSE-AGPL-3.0` と `LICENSE-COMMERCIAL` がある。
  README: "This software is dual-licensed by Element Creations Ltd (Element)."
- Element Web v1.12.36 には `LICENSE-AGPL-3.0` `LICENSE-GPL-3.0` `LICENSE-COMMERCIAL` がある。
- 商用ライセンスの問い合わせ先として `licensing@element.io` が記載されている。条件は個別契約。
- Synapse は以前 `matrix-org/synapse` にあり Apache 2.0 だったが、現在の開発は `element-hq/synapse` (この経緯は記憶によるもので、今回は確認していない)。

## 用語の整理

- **Matrix**: 通信規格。非営利の Matrix.org Foundation が管理 (`matrix-org`)。
- **Element**: Matrix 対応のクライアントの名前で、それと Synapse を開発する会社の名前でもある (`element-hq`)。
- **Synapse**: サーバ実装。

## 有償版との違い (README の記載)

Synapse の README は Element Server Suite (ESS) を公式の導入手段としている。エディションは 3 つ。

| エディション | 位置づけ (ess-helm の README) |
|---|---|
| ESS Community | 無償、AGPLv3。"tailored to small-/mid-scale, non-commercial community use cases with up to 100 users" |
| ESS Pro | 商用。100 ユーザー超の業務利用向け |
| ESS TI-M | ドイツの医療向け規格に対応した ESS Pro の特別版 |

ESS Pro の追加機能として挙げられているもの: Synapse Pro (マルチテナント、自動スケール、高可用性)、
Secure Border Gateway、LDAP / SCIM によるユーザー管理 (Advanced IAM)、添付ファイルのマルウェア検査、
監査 (AuditBot)、AdminBot、LDAP 認証、メディアの S3 保存、最小構成のコンテナイメージ。

- 「非商用・100 ユーザーまで」は README にある製品の位置づけで、ライセンス自体は AGPL v3。
  AGPL に利用目的や人数の制限はないので、利用条件ではないと読める (こちらの解釈)。
- 上の追加機能が、無償の Synapse 単体でどこまで使えるかは確認していない。
- 今回の Docker Compose 構成は ESS ではなく、README が「スタンドアロン導入」と呼ぶ方法。

## AGPL v3 で気を付ける点 (一般的な理解。法的な判断ではない)

- **無改変で社内利用するだけ**なら、通常ソース公開の義務は問題にならない。
- **改変したものをネットワーク越しに利用者へ提供する**場合、その利用者に改変後のソースを提供する義務がある。
- **無改変での再配布 (顧客への納品物に同梱するなど) は可能**。ただし配布側に義務が生じる。
  - AGPL v3 の全文と、著作権表示・免責表示を付ける。
  - 対応するソースコードを入手できるようにする (同梱、3 年以上有効な書面での申し出、同じ場所からのダウンロードのいずれか)。
    上流のリポジトリを指すだけで足りるかは解釈が分かれるので、該当バージョンのソースを自社でも保管しておくのが安全。
  - 受け取った側の権利を契約で狭めない (再配布禁止・改変禁止の上乗せはできない)。
- **自社ソフトと一緒に納める場合**
  - 別プロセスで動き、HTTP の API でやり取りするだけ (ボット、連携サービス、**iframe で埋め込むウィジェット**) なら、
    単なる集積物として自社コードに AGPL は及ばないと解釈されるのが通例。
  - Synapse のモジュール (Synapse 内部に読み込まれる Python プラグイン) を自作する、Element Web のコードを改造して自社画面に統合する、
    といった形は派生物になる可能性が高く、自社コードも AGPL での公開義務を負う。
- 納品先が改変してネットワーク越しに提供すれば、納品先に同じ義務が生じる。
- AGPL は「Element」の名称やロゴの使用権を与えない。商標は別に確認する。
- Docker イメージには PostgreSQL や各種ライブラリなど別ライセンスのソフトも入っている。それぞれの表示義務も対象になる。
- これらを避けたい場合のために、Element は有償の商用ライセンスを用意している。

## 未確認

- 商用ライセンスの価格と条件、ESS の料金。
- Element X iOS、他のサーバ実装 (Dendrite など)、他のクライアントのライセンス。
- 各 Docker イメージに含まれる第三者ソフトウェアの一覧。
