# KyuubiMask for Linux（プロトタイプ）

Linuxのデスクトップ通知の内容をマスクします。通知が来たことは分かりますが、
送信元・件名・本文は画面に出ません。
[Android版KyuubiMask](https://github.com/soraiyu/KyuubiMask) のLinux版で、
考え方は同じ、仕組みはLinuxの通知デーモンに合わせた形です。
画面共有中、発表中、人の目がある場所で作業するときに。

完全オフライン。ネットワークアクセスなし、アカウントなし、テレメトリなし。MIT。

## 仕組み

freedesktop通知仕様には横取りフックがないため、通知デーモン自体は
置き換えません。すでに使っているデーモンの**マスクモード**を切り替えます。

- **mako**（Wayland/wlroots）: mako設定の `[mode=kyuubimask]` セクションを
  `makoctl mode` で切り替え。
- **dunst**（X11/Wayland）: `kyuubimask setup-dunst` で `dunstrc` の末尾に
  マスクルールを追加し（バックアップ付き）、`kyuubimask on/off` で
  `dunstctl rule kyuubimask enable/disable` を切り替えます。ルールは
  dunst起動時に有効な状態で始まるため、OFFにするまでマスクされたままです。
  共有前に切り替え忘れても漏れない、フェイルセーフな形です。

マスク中はどの通知も `新しい通知` とだけ表示されます。アプリ名も件名も
本文もアイコンも出ません。元の通知はデーモンの履歴に残るので、
会議のあとで読み返せます。

## 使い方

```sh
# 最初に1回、使っているデーモンに合わせて:
./bin/kyuubimask setup-mako    # または ./bin/kyuubimask setup-dunst

./bin/kyuubimask on       # マスクON
./bin/kyuubimask off      # マスクOFF
./bin/kyuubimask toggle
./bin/kyuubimask status
```

`toggle` をコンポジタ/WMのキーに割り当てるか、wlroots環境では
xdg-desktop-portal-wlr 経由で画面共有中だけ自動ONにもできます
（`config/portal-wlr-screencast.conf` 参照）。

### 設定

`config/config.ini.example` を `~/.config/kyuubimask/config.ini` にコピー:

- `mask_text` — 内容の代わりに出す文字（既定 `新しい通知`）
- `show_app_name` — 送信元アプリ名も出す
- `mask_critical` — 緊急度criticalの通知もマスクする
  （`false` でcriticalだけ素通し。現状dunstのみ）

設定変更後は `setup-dunst` を再実行してください（管理ブロックを
更新します。dunst 1.10未満では再起動が必要です）。makoは管理セクションを
消して `setup-mako` を再実行するか、`[mode=kyuubimask]` を直接
編集してください。

## 確認済み / 未確認

確認済み（ヘッドレスVM、Xvfb仮想画面＋実物のdunst、スクリーンショットは `docs/`）:

- マスクOFFでは通知の件名・本文が表示される
- `kyuubimask on` 後は同じ通知が `新しい通知` だけになる
- `kyuubimask off` で再び内容が表示される。`dunstctl reload` のない
  dunst 1.9.2（Ubuntu noble）で確認済みで、ルール切替方式なら動く
- `mask_critical = false` ではcritical通知だけ内容が表示され、
  通常通知はマスクされたまま（目視確認済み）
- 設定生成のユニットテスト: `python3 -m unittest discover -s tests`

未確認:

- 実Waylandセッションでのmakoモード切替（設定はmanページ準拠。
  テストVMにコンポジタがない）
- 画面共有開始時の自動切替（portal-wlrレシピ未検証）
- GNOME / KDE: マスクモードの仕組み自体がない。GNOMEはShell拡張が必要、
  KDEは共有中の応答不可が標準搭載。このプロトタイプの範囲外
- 通知履歴（`dunstctl history`）には元の文面が残ります（あとで読むため）。
  ロック解除済みセッションに触れる人は読める点に注意

## テスト

```sh
python3 -m unittest discover -s tests -v   # ユニットテスト
./tests/integration-xvfb.sh                # 実dunst＋スクリーンショット
```

統合テストには Xvfb、dbus、dunst、libnotify-bin、ffmpeg が必要です
（`sudo apt install xvfb dbus dunst libnotify-bin ffmpeg`）。

## ライセンス

MIT
