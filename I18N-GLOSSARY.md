# Solve10 言葉の一覧（用語集）

画面の文を 6 つの言語（日本語 ja・英語 en・スペイン語 es・ポルトガル語（ブラジル）pt-BR・ドイツ語 de・フランス語 fr）で
そろえるための一覧。**文を変えたり足したりするときは、この一覧の言葉に合わせ、6 つの言語の全部を直す**（CLAUDE.md）。
この一覧に無い言葉を新しく決めたら、ここにも足す。

- 正は日本語（`ja`）。英語（`en`）は 7.7 からの文をそのまま基準にする
- 辞書の仕組み（キー・置き換えの印・単数と複数）は GAME-SPEC 13 章、Web のデイリーは DAILY-SPEC 16 章
- 2026-12-07 に作った（本編 11.27・デイリー D1.23 の前。ブランチ `lang-4`）

---

## 1. 調べたもと

訳す前に、それぞれの言語で、ほかの毎日のパズル（Wordle とその各国版）・数のゲーム・その国の学校の数学の言い方を調べた。
（検索の結果から読んだもの。ページの中身が古い・第三者のサイトのものもあるので、言葉の使われ方の手がかりとしてだけ使った）

| 言語 | 見たもの | 分かったこと |
|---|---|---|
| es | Wordle en español の記事（[Genbeta](https://www.genbeta.com/web/wordle-espanol-tiene-nueva-version-dificil-tildes-parece-que-rachas-original-se-han-perdido)・[Vandal](https://vandal.elespanol.com/noticia/1350788138/wordle-en-espanol-y-tildes-hoy-viernes-13-de-marzo-pistas-y-solucion-a-la-palabra-oculta/)・[educaciontrespuntocero](https://www.educaciontrespuntocero.com/?p=180358)） | 連続は **racha**、統計は **estadísticas**、ヒントは **pista(s)**。読者へは **tú**（«tienes», «puedes»） |
| es | 学校の演算の順（[lifeder: jerarquía de operaciones](https://www.lifeder.com/jerarquia-de-operaciones/)・[Nueva Escuela Mexicana（SEP）](https://nuevaescuelamexicana.sep.gob.mx/contenido/coleccion/jerarquia-de-operaciones-4/)・[Xunta de Galicia の教材](https://edu.xunta.gal/centros/iesfoz/aulavirtual/mod/resource/view.php?id=12725)） | **paréntesis**・**potencia**（累乗）・**factorial**。「まず括弧、次に累乗」 |
| pt-BR | Termo（Wordle のブラジル版）の記事（[O Povo](https://www.opovo.com.br/noticias/tecnologia/2022/01/27/wordle-termo-e-letreco-como-jogar-e-dicas-do-game-que-e-febre-no-twitter.html)・[Canaltech](https://canaltech.com.br/games/dicas-para-jogar-wordle-e-termo/)・[Olhar Digital](https://olhardigital.com.br/2022/10/31/dicas-e-tutoriais/quais-as-melhores-dicas-para-jogar-o-termo/)） | 統計は **estatísticas**、連続は **sequência**、ヒントは **dica(s)**。読者へは **você** |
| pt-BR | 学校の式の計算（[Toda Matéria: expressões numéricas](https://www.todamateria.com.br/expressoes-numericas/)・[Nova Escola の授業案](https://novaescola.org.br/planos-de-aula/fundamental/8ano/matematica/nao-esqueca-os-parenteses/1767)・[Descomplica](https://descomplica.com.br/blog/expressoes-numericas/)） | **parênteses**・**potenciação / potência**・**fatorial**（ブラジルの綴り。ポルトガルは factorial） |
| de | Wordle の独語版の記事（[familie.de](https://www.familie.de/online-spiele/gehirntraining-fuer-boomer-dieses-deutsche-wordle-stellt-dich-auf-die-probe--01KHNZVWMEEV1R3N5AGCQE413X)・[GIGA](https://www.giga.de/games/das-deutsche-wordle-jetzt-koennen-fans-auch-taegliche-raetsel-auf-deutsch-loesen--01K6ASQB7CEAWE40N5MVYKX1AG)・[t-online](https://www.t-online.de/spiele/online-spiele/id_100143350/wie-wordle-aber-auf-deutsch-wortquiz-gratis-spielen.html)） | 「tägliche **Rätsel**」・**Statistik**・連続は **Serie**（Gewinnserie）。読者へは **du** |
| de | 学校の演算の順（[studyflix: Punkt vor Strich](https://studyflix.de/mathematik/punkt-vor-strich-2819)・[mathegym](https://mathegym.de/mathe/verbindung-der-grundrechenarten-in-mit-potenzen/uebung/t/333/4)・[Wikipedia: Rechengesetze](https://de.wikipedia.org/wiki/Rechengesetze)） | 「**Klammer** vor **Potenz** vor Punkt vor Strich」。式は **Term**、階乗は **Fakultät** |
| fr | Sutom（Wordle のフランス版）の記事（[Dexerto](https://www.dexerto.fr/jeux-video/comment-jouer-a-sutom-la-version-francaise-de-wordle-1472987/)・[Millenium](https://www.millenium.org/news/395301.html)・[App Store](https://apps.apple.com/FR/app/id1606876219)） | 統計は **statistiques**、連続は **série**。読者へは **tu** が多い |
| fr | 数のゲーム「Le compte est bon」と学校の教材（[éduscol](https://media.eduscol.education.fr/file/education_prioritaire_et_accompagnement/11/4/jeux_nombres-fcompteestbon_115114.pdf)・[académie de Rennes の規則](https://ecole-primaire-marc-bourhis-tregunc.ac-rennes.fr/sites/ecole-primaire-marc-bourhis-tregunc.ac-rennes.fr/IMG/pdf/le_compte_est_bon_-_niveau_3_-_regle_jeu.pdf)・[APMEP](https://bibnum.publimath.fr/AAA/AAA10030.pdf)） | 数を組み合わせて目標の数を作るゲームの、フランスでの定番。**opérations**・**parenthèses**・**puissance**・**factorielle** |

「24 のゲーム」は、どの言語でも名前を訳さず「24」と呼ばれることが多く、決まった画面の言葉は見つからなかった。

---

## 2. 呼びかけ方

| 言語 | 使う形 | 理由 |
|---|---|---|
| es | **tú** | Wordle のスペイン語版とその記事・スマホのカジュアルゲームは tú がふつう。usted は役所・銀行の画面の調子で、このゲームには硬い |
| pt-BR | **você** | ブラジルのゲームと Termo は você。tu は地域によって使うが、全国向けの画面では você がふつう |
| de | **du** | ドイツ語のゲーム・Wordle の独語版は du。Sie は仕事のソフトの調子になる |
| fr | **tu** | Sutom などの毎日のパズル・カジュアルゲームは tu が多い。共有の文（友達へ送る）とも合う。vous は丁寧すぎて、落ち着いた調子より事務的になる |

- 説明の文は、なるべく呼びかけない形（命令形の短い文か、名詞で終える形）にする。呼びかけが要るときだけ上の形を使う
- 1 つの言語の中で混ぜない（es で usted の命令形、fr で vous を出さない）

---

## 3. 言葉の一覧

| 日本語 | en | es | pt-BR | de | fr | メモ |
|---|---|---|---|---|---|---|
| Solve10（ゲームの名前） | Solve10 | Solve10 | Solve10 | Solve10 | Solve10 | **名前は Solve10。どの言語でも訳さず、この形で書く**（11.56・D1.38。2026-12-16 に Make10 から替えた。ドメイン make10.app・保存のキーは make10 のまま。アプリの ID は 2026-12-18 から app.solve10）。共有の文の頭の `Solve10 DAILY #番号` も、どの言語でも同じ（並べて見たときに同じゲームだと分かるように） |
| 問題（1 問） | puzzle | acertijo | enigma | Rätsel | énigme | es の problema は「No hay problema」（問題ない）と読めるので避けた。pt の desafio・fr の défi は挑戦モードの名前なので避けた |
| クラシック | Classic | Clásico | Clássico | Klassisch | Classique | |
| フリープレイ | Free Play | Juego libre | Jogo livre | Freies Spiel | Jeu libre | |
| 挑戦モード | Challenge | Desafío | Desafio | Herausforderung | Défi | de は長いが、ゲームで定着している語。上のバーで収まることを確かめる |
| デイリー | Daily | Acertijo del día | Enigma do dia | Tagesrätsel | Énigme du jour | 「その日の問題」の形。es の Diario（日記・新聞）、pt の Diário を避けた |
| ヒント | Hint | Pista | Dica | Tipp | Indice | |
| ギブアップ（ボタン） | Give up | Rendirse | Desistir | Aufgeben | Abandonner | |
| ギブアップ（した後の印） | Gave up | Rendido | Desistiu | Aufgegeben | Abandonné | カレンダーの凡例にも出る |
| 別解 | Other solutions | Otras soluciones | Outras soluções | Weitere Lösungen | Autres solutions | |
| 解答例 | Solution | Solución | Solução | Lösung | Solution | |
| 正解（解いた） | Solved | Resuelto | Resolvido | Gelöst | Résolu | 正解の「10」の下には字を出さない（11.17） |
| 正解率（みんなの結果の見出し） | Solve rate | Aciertos | Acertos | Gelöst | Réussite | 数字（`62%`）の下の 68px の枠に 1 行で収める。「Tasa de acierto」などは 71〜84px ではみ出したので、数字と組んで読める短い語にした（11.29・D1.25）。共有の文の中の言い方（tasa de acierto など）はそのまま |
| 未達成（遊ばなかった日） | Missed | Sin jugar | Perdido | Verpasst | Manqué | |
| 連続日数 | Streak | Racha | Sequência | Serie | Série | |
| 最長（連続日数の最長） | Max streak | Mejor racha | Recorde | Längste Serie | Meilleure série | pt-BR は 11.29 で「Melhor sequência」から短くした（320×568 の統計の枠 84px に 88px ではみ出した。隣の「Sequência」と並ぶので「Recorde」で通じる） |
| 共有 | Share | Compartir | Compartilhar | Teilen | Partager | |
| 設定 | Settings | Ajustes | Configurações | Einstellungen | Paramètres | Android の設定の画面の呼び名に合わせた |
| 遊び方 | How to play | Cómo jugar | Como jogar | Anleitung | Comment jouer | de の Spielanleitung は長いので Anleitung |
| 統計 | Stats | Estadísticas | Estatísticas | Statistik | Statistiques | |
| プライバシーポリシー（設定の行。11.55） | Privacy policy | Política de privacidad | Política de privacidade | Datenschutzerklärung | Politique de confidentialité | 各国のアプリとサイトでふつうの呼び名。de は Datenschutz（短い）ではなく文書の名前の Datenschutzerklärung。320×568 で行に 1 行で収まる |
| プライバシーの選択（広告の同意を変える設定の行。11.59） | Privacy choices | Opciones de privacidad | Opções de privacidade | Datenschutzoptionen | Choix de confidentialité | Google の UMP の「privacy options」の呼び名に合わせた。プライバシーポリシー（文書）と分ける。de は Datenschutzerklärung（文書）と別の語 |
| 広告（リワード。11.59） | ad | anuncio | anúncio | Werbung | pub | 「広告を見て、ヒントを 1 つもらいますか？」の形（Watch an ad to get 1 hint? など）。fr はゲームでふつうの短い pub（publicité より軽い）。de は Werbung（Anzeige より画面の広告の言い方）。ボタンは「見る」（Watch・Ver・Assistir・Ansehen・Regarder）。読み込めないときは「時間をおいて試してください」をデータ移行の通信の失敗（`daily.move_net`）と同じ言い方にした |
| ライセンス（設定の行とシートの題。11.55） | Licenses | Licencias | Licenças | Lizenzen | Licences | 複数（フォントとソフトウェアの複数のライセンス）。ライセンスの本文（OFL・MIT）は訳さない |
| フォント（ライセンスの節見出し。11.61 までは「字」） | Fonts | Fuentes | Fontes | Schriften | Polices | es の tipografías・de の Schriftarten は長いので短い語 |
| ソフトウェア（ライセンスの節見出し。11.61 までは「部品」） | Software | Software | Software | Software | Logiciels | Capacitor・広告・AndroidX などをまとめて言う。plugin はゲームの画面では使わない |
| 全部消す | Clear all | Borrar todo | Limpar tudo | Alles löschen | Tout effacer | |
| 難易度 EASY / NORMAL / HARD / CHALLENGE（統計の帯） | EASY / NORMAL / HARD / CHALLENGE | 同じ | 同じ | 同じ | 同じ | **訳さない**（11.34。ユーザーの指示。上のバーの `TIER_NAME` と同じ英語の大文字。辞書ではなく定数 `BAND_NAME`。11.27〜11.33 は訳していた（Easy・Fácil・Leicht・Facile など）） |
| 累乗 | power | potencia | potência | Potenz | puissance | 学校の言葉 |
| 階乗 | factorial | factorial | fatorial | Fakultät | factorielle | |
| 括弧 | parentheses | paréntesis | parênteses | Klammer(n) | parenthèses | |
| グレーの括弧（遊び方。11.32） | Gray parentheses have no effect | Los paréntesis grises no cambian nada | Parênteses cinza não fazem diferença | Graue Klammern ändern nichts | Les parenthèses grises ne changent rien | 文は 11.31 まで式の下に出していたものと同じ（日本語だけ体言止めに）。Web のデイリーで 1 行に収まる長さ |
| 演算子（演算） | operations | operaciones | operações | Rechenarten | opérations | 画面では「演算」の意味でしか使わない |
| 記号（盤の上の部品） | symbol | símbolo | símbolo | Zeichen | signe | |
| 式 | expression | expresión | expressão | Term | expression | de は学校の言葉 Term |
| 途中の値（設定） | Show intermediate values | Valores intermedios | Valores intermediários | Zwischenwerte zeigen | Valeurs intermédiaires | 設定の行に収まるよう、名詞の形 |
| タップで配置 | Tap to place | Tocar para colocar | Tocar para posicionar | Tippen zum Platzieren | Toucher pour placer | 遊び方の文の中でも同じ形で呼ぶ |
| 効果音 | Sound effects | Efectos de sonido | Efeitos sonoros | Soundeffekte | Effets sonores | |
| 音量（設定。11.30） | Volume | Volumen | Volume | Lautstärke | Volume | 効果音の行のすぐ下。1 語の名詞。320×568 で行に収まる |
| 振動 | Vibration | Vibración | Vibração | Vibration | Vibration | |
| 正解の演出 | Solve animation | Animación al resolver | Animação ao resolver | Lösungsanimation | Animation de réussite | |
| ヒント前の確認 | Confirm before hints | Confirmar antes de una pista | Confirmar antes da dica | Tipp bestätigen | Confirmer avant un indice | de は 11.29 で「Vor Tipps nachfragen」から短くした（スイッチの名前として、するかどうかが分かる形） |
| ~~進捗をリセット~~ | Reset progress | Restablecer progreso | Redefinir progresso | Fortschritt zurücksetzen | Réinitialiser la progression | 11.50 で設定の行をやめ、開発者パネルのボタンだけにした（辞書から消した。当時の訳の記録として残す） |
| 段階（ヒントの 1〜3） | step | paso | etapa | Stufe | étape | |
| ダークモード（Web） | Dark mode | Modo oscuro | Modo escuro | Dunkelmodus | Mode sombre | |
| データ移行（Web） | Transfer data | Transferir datos | Transferir dados | Daten übertragen | Transférer les données | |
| 言語（設定の行の名前） | 言語 / Language | 言語 / Language | 言語 / Language | 言語 / Language | 言語 / Language | **どの言語でも同じ文**（読めない言語になっていても、日本語か英語の分かる人が見つけられるように。7.6 の決まりのまま） |
| 言語の名前 | English | Español | Português (Brasil) | Deutsch | Français | **その言語自身で書く**。どの言語の画面でも同じ文 |
| 自動（言語） | Auto | Automático | Automático | Automatisch | Automatique | 自動のときは「自動（今の言語）」の形 |
| オフラインで（ストアの掲載。2026-12-21） | offline | sin conexión | offline | offline | hors ligne | 画面には出ない。`store/listing/` の詳しい説明だけ。pt-BR・de はふつうに使う英語のまま |
| 10 を作る（ストアの見出し。2026-12-21） | Make 10 | Haz 10 | Faça 10 | Bilde 10 | Fais 10 | 遊び方の最初の行（`help` の見本の上の文）と同じ動詞。4 つの数字は números・números・Zahlen・nombres（遊び方と同じ。en の見出しだけ digits） |

---

## 4. 文の調子の決まり

- **落ち着いた、短い言い方**（BRAND.md 8 章「言葉」）。ゲームの画面として自然な言い方にし、機械的な直訳にしない。
  英語を下書きにして、日本語の意味からずれていないかも見る
- **感嘆の「!」を使わない。スペイン語の「¡」も使わない**（10.9・D1.5 の決まりを 6 つの言語に広げた）。
  階乗の `!`（`4!`・`12!`・`( 3! )!`・「¿Qué es !?」の記号）は記号なので別。ケース `i18n` と `qa/dict_check.py` が見る
- 疑問は、その言語の形にする（es は `¿…?`、fr は `?` の前に詰めない空白 U+00A0）
- **説明の括弧は多用しない**。括弧は「（自動の）今の言語」「（残り）」のように、日本語・英語でも括弧の所だけにする
- 区切りは、英語と同じ「 · 」（中黒の前後に空白）。全角の空白は使わない
- 太字の見出しとその説明は、英語と同じ「**見出し** · 説明」の形
- ヒントのラベル（使う記号・形・解答例）は、英語と同じくコロンを付けず、中身との間を CSS の余白で空ける
- **ゲームの中の記号（+ − × ÷ ^ ! ( )）は、どの言語でも今の形のまま。** ドイツ語圏で割り算に `:` を使うことがあっても、
  ゲームの記号は `÷` のまま変えない。式の書き方（空白の入れ方・`2 ^ 3 ^ 2`）も変えない
- 数と単位: 時間は `1:23` の形（どの言語も同じ）。秒の単位は `s`（fr は数との間に U+00A0）。百分率は `{pct}%`（fr だけ `{pct} %`。空白は U+00A0）。ホームの割合 `home.pct` は、de・fr が `10,6 %`・pt-BR が `10,6%`（小数点 `home.decimal` はコンマ・空白は U+00A0。11.62・11.63）。es は国によって違うので `10.6%` のまま
- 統計の「解いた問題」などの数には、4 つの言語では単位（acertijos・enigmas・Rätsel・énigmes）を付けない。名前が数えるものを言うので数字だけ（11.28。360px で枠からはみ出したため）
- コピーできなかったときは短く: `No se copió`・`Não copiado`・`Nicht kopiert`・`Copie impossible`（11.28。320px で 1 行に収めるため）
- 日付・曜日・月の名前は辞書に書かず、`Intl.DateTimeFormat` でその言語の形にする（GAME-SPEC 13 章）
- 単数・複数は `{one:…, other:…}` で持ち、`Intl.PluralRules` で選ぶ（fr・pt-BR は 0 も one になる。文はそれで自然に読めるようにする）
- 訳が無いキーは英語で出る（日本語ではなく）。ただし公開する版では、6 つの言語の全部のキーをそろえる（ケース `i18n` が止める）

---

## 5. 迷った言葉と決め方

| 言葉 | 決めたこと | 理由 |
|---|---|---|
| 「問題」の訳 | es acertijo・pt enigma・de Rätsel・fr énigme | 数学の「problema」は「問題ない」と読める文が出る（「Hoy no hay problema」）。pt・fr の「挑戦」に当たる語（desafio・défi）は挑戦モードの名前に使うので、問題の意味には使わない |
| 「デイリー」の訳 | 「その日の問題」の形（Acertijo del día・Enigma do dia・Tagesrätsel・Énigme du jour） | es の Diario・pt の Diário は「日記・新聞」と読める。どの言語でも「今日の 1 問」の言い方が毎日のパズルでふつう。共有の文の `Solve10 DAILY` は訳さない（名前の一部として扱う） |
| 挑戦モード（de） | Herausforderung | 英語の Challenge をそのまま使う案もあったが、ゲームの画面でもふつうの語を選んだ。上のバーで「Herausforderung 123/456」が収まらなければ短くする（そのときはこの表も直す） |
| 難易度の名前 | **訳さない**（11.34。英語の大文字 EASY・NORMAL・HARD・CHALLENGE） | 上のバーの難易度（`TIER_NAME`）と同じ形にそろえる（ユーザーの指示）。11.27〜11.33 は「英語のまま大文字で出すと、統計の中でそこだけ強く見える」として訳していた |
| 言語の行の名前 | 「言語 / Language」のまま | 7.6 の「読めない言語になっていても見つけられる」を守る。各言語の語を足すと行に収まらない |
| ギブアップ（es） | Rendirse／Rendido | 「Me rindo」も多いが、ボタンと印の形をほかの言語と同じ（動詞の原形・過去分詞）にそろえた |
| 未達成（pt） | Perdido | 「Não jogado」は「遊んでいない」（カレンダーの日の説明）に使い、凡例は短くした |
