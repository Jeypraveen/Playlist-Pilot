# Songs to verify

**Current status (seed catalog):** All seed songs except **`#98 The Life of Ram`** are `verified=1`. See `data/VERIFICATION_REPORT.md` for per-song verification sources and notes.

**What `verified=1` covers:** `verified=1` covers **only** title, artist/singers/composer, language, approximate duration, and vocals. **`bass`, `tempo`, and `mood` (and description) are subjective AI-assisted labels**, not audio measurements.

**Known `NULL` metadata gaps (left `NULL` intentionally — never invented):**
- `#98 The Life of Ram` (Govind Vasantha): `verified=0` until the original Tamil *96* track duration is checked directly (`singers='Pradeep Kumar'`, `composer='Govind Vasantha'`, `film='96'`, `year=2018` are populated).
- `composer`: populated for all 26 Tamil songs (`#76–#100`, `#102`), `#75 Hasta que Te Conocí` (`Juan Gabriel`), and `#101 The Nights` (`Avicii`); left `NULL` for English `#1–#40` and Spanish `#41–#74` where multi-writer publishing credits were not audited individually.
- `film`: populated for all 25 Tamil film songs (`#76–#98`, `#100`, `#102`); left `NULL` for non-film singles/album tracks (`#1–#75`, `#99 Enjoy Enjaami`, `#101 The Nights`).

After checking a remaining song or gap, update `data/seed.sql` (or use the admin API).

| id | title | artist | language | approx. length | vocals |
|---|---|---|---|---|---|
| 1 | Blinding Lights | The Weeknd | english | 3:20 | male |
| 2 | Save Your Tears | The Weeknd | english | 3:35 | male |
| 3 | Starboy | The Weeknd | english | 3:50 | male |
| 4 | Levitating | Dua Lipa | english | 3:23 | female |
| 5 | Don't Start Now | Dua Lipa | english | 3:03 | female |
| 6 | Shape of You | Ed Sheeran | english | 3:53 | male |
| 7 | Perfect | Ed Sheeran | english | 4:23 | male |
| 8 | Photograph | Ed Sheeran | english | 4:18 | male |
| 9 | Bad Guy | Billie Eilish | english | 3:14 | female |
| 10 | Ocean Eyes | Billie Eilish | english | 3:20 | female |
| 11 | Someone Like You | Adele | english | 4:45 | female |
| 12 | Rolling in the Deep | Adele | english | 3:48 | female |
| 13 | Billie Jean | Michael Jackson | english | 4:54 | male |
| 14 | Beat It | Michael Jackson | english | 4:18 | male |
| 15 | Dreams | Fleetwood Mac | english | 4:17 | female |
| 16 | Go Your Own Way | Fleetwood Mac | english | 3:43 | male |
| 17 | Do I Wanna Know? | Arctic Monkeys | english | 4:32 | male |
| 18 | R U Mine? | Arctic Monkeys | english | 3:22 | male |
| 19 | Sunflower | Post Malone and Swae Lee | english | 2:38 | duet |
| 20 | Circles | Post Malone | english | 3:35 | male |
| 21 | HUMBLE. | Kendrick Lamar | english | 2:57 | male |
| 22 | Lose Yourself | Eminem | english | 5:26 | male |
| 23 | SICKO MODE | Travis Scott | english | 5:12 | male |
| 24 | Mr. Brightside | The Killers | english | 3:42 | male |
| 25 | Yellow | Coldplay | english | 4:26 | male |
| 26 | Fix You | Coldplay | english | 4:55 | male |
| 27 | Bohemian Rhapsody | Queen | english | 5:54 | group |
| 28 | Another One Bites the Dust | Queen | english | 3:35 | male |
| 29 | Get Lucky | Daft Punk | english | 6:09 | male |
| 30 | Uptown Funk | Mark Ronson and Bruno Mars | english | 4:30 | male |
| 31 | Heat Waves | Glass Animals | english | 3:59 | male |
| 32 | As It Was | Harry Styles | english | 2:47 | male |
| 33 | drivers license | Olivia Rodrigo | english | 4:02 | female |
| 34 | good 4 u | Olivia Rodrigo | english | 2:58 | female |
| 35 | Love Story | Taylor Swift | english | 3:55 | female |
| 36 | Love Story (Taylor's Version) | Taylor Swift | english | 3:56 | female |
| 37 | Cruel Summer | Taylor Swift | english | 2:58 | female |
| 38 | Riders on the Storm | The Doors | english | 7:14 | male |
| 39 | Midnight City | M83 | english | 4:04 | male |
| 40 | The Night We Met | Lord Huron | english | 3:28 | male |
| 41 | Despacito | Luis Fonsi and Daddy Yankee | spanish | 3:49 | duet |
| 42 | Gasolina | Daddy Yankee | spanish | 3:13 | male |
| 43 | Tití Me Preguntó | Bad Bunny | spanish | 4:03 | male |
| 44 | Me Porto Bonito | Bad Bunny and Chencho Corleone | spanish | 2:58 | duet |
| 45 | Ojitos Lindos | Bad Bunny and Bomba Estéreo | spanish | 4:18 | duet |
| 46 | Dákiti | Bad Bunny and Jhayco | spanish | 3:25 | duet |
| 47 | Callaíta | Bad Bunny | spanish | 4:11 | male |
| 48 | Mi Gente | J Balvin and Willy William | spanish | 3:09 | duet |
| 49 | Ginza | J Balvin | spanish | 2:51 | male |
| 50 | Danza Kuduro | Don Omar and Lucenzo | spanish | 3:19 | duet |
| 51 | Hawái | Maluma | spanish | 3:20 | male |
| 52 | Felices los 4 | Maluma | spanish | 3:50 | male |
| 53 | Tusa | Karol G and Nicki Minaj | spanish | 3:20 | duet |
| 54 | Provenza | Karol G | spanish | 3:30 | female |
| 55 | Bichota | Karol G | spanish | 2:58 | female |
| 56 | Pepas | Farruko | spanish | 4:47 | male |
| 57 | Taki Taki | DJ Snake with Selena Gomez, Ozuna and Cardi B | spanish | 3:32 | group |
| 58 | La Camisa Negra | Juanes | spanish | 3:36 | male |
| 59 | A Dios le Pido | Juanes | spanish | 3:25 | male |
| 60 | Corazón Partío | Alejandro Sanz | spanish | 5:46 | male |
| 61 | Rayando el Sol | Maná | spanish | 4:10 | male |
| 62 | En el Muelle de San Blás | Maná | spanish | 5:53 | male |
| 63 | De Música Ligera | Soda Stereo | spanish | 3:32 | male |
| 64 | Lamento Boliviano | Enanitos Verdes | spanish | 3:42 | male |
| 65 | Eres | Café Tacvba | spanish | 4:30 | male |
| 66 | Bidi Bidi Bom Bom | Selena | spanish | 3:25 | female |
| 67 | Como la Flor | Selena | spanish | 3:06 | female |
| 68 | Suavemente | Elvis Crespo | spanish | 4:27 | male |
| 69 | Vivir Mi Vida | Marc Anthony | spanish | 4:12 | male |
| 70 | La Bicicleta | Carlos Vives and Shakira | spanish | 3:47 | duet |
| 71 | Antología | Shakira | spanish | 4:17 | female |
| 72 | Bésame Mucho | Luis Miguel | spanish | 5:01 | male |
| 73 | Amorfoda | Bad Bunny | spanish | 2:33 | male |
| 74 | Con Altura | Rosalía and J Balvin | spanish | 2:41 | duet |
| 75 | Hasta que Te Conocí | Juan Gabriel | spanish | 7:00 | male |
| 76 | Why This Kolaveri Di | Anirudh Ravichander | tamil | 4:19 | male |
| 77 | Vaseegara | Harris Jayaraj | tamil | 5:00 | female |
| 78 | New York Nagaram | A. R. Rahman | tamil | 6:20 | male |
| 79 | Munbe Vaa | A. R. Rahman | tamil | 5:58 | duet |
| 80 | Hosanna | A. R. Rahman | tamil | 5:30 | male |
| 81 | Omana Penne | A. R. Rahman | tamil | 5:00 | duet |
| 82 | Mannipaaya | A. R. Rahman | tamil | 6:35 | duet |
| 83 | Snehidhane | A. R. Rahman | tamil | 6:05 | female |
| 84 | Pachai Nirame | A. R. Rahman | tamil | 5:55 | male |
| 85 | Chinna Chinna Aasai | A. R. Rahman | tamil | 4:55 | female |
| 86 | Kadhal Rojave | A. R. Rahman | tamil | 5:00 | male |
| 87 | Urvasi Urvasi | A. R. Rahman | tamil | 5:40 | male |
| 88 | Mustafa Mustafa | A. R. Rahman | tamil | 6:20 | male |
| 89 | Anjali Anjali | A. R. Rahman | tamil | 5:30 | duet |
| 90 | Nenjukkul Peidhidum | Harris Jayaraj | tamil | 6:05 | male |
| 91 | Kadhaippoma | Leon James | tamil | 4:40 | male |
| 92 | Kannaana Kanney | D. Imman | tamil | 5:30 | male |
| 93 | Rowdy Baby | Yuvan Shankar Raja | tamil | 4:40 | duet |
| 94 | Arabic Kuthu | Anirudh Ravichander | tamil | 4:40 | duet |
| 95 | Vaathi Coming | Anirudh Ravichander | tamil | 3:50 | group |
| 96 | Aalaporan Thamizhan | A. R. Rahman | tamil | 5:50 | group |
| 97 | Kaathalae Kaathalae | Govind Vasantha | tamil | 4:00 | duet |
| 98 | The Life of Ram | Govind Vasantha | tamil | 5:50 | male |
| 99 | Enjoy Enjaami | Dhee and Arivu | tamil | 4:40 | duet |
| 100 | Megham Karukkatha | Anirudh Ravichander | tamil | 4:52 | male |
| 101 | The Nights | Avicii | english | 2:56 | male |
| 102 | Hukum | Anirudh Ravichander | tamil | 3:27 | male |
