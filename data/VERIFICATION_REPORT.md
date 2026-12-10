# Catalog & Multilingual Text Verification Report (Stage A6)

**Date:** 2026-12-10  
**Status:** **No songs have been marked `verified=1` yet, and neither "The Nights" nor "Hukum" has been inserted into `data/seed.sql`.** Waiting for your review and batch approval.  
**Criteria:** Checked each of the 100 songs in `data/TO_VERIFY.md` via web search (`en.wikipedia.org` and music databases) for existence of title/artist (composer for Tamil film songs), language, approximate duration (within ±15 seconds treated as `MATCH`, >15 seconds flagged as `MISMATCH`), and vocals (`male` / `female` / `duet` / `group`).

---

## 1. Summary

| Group | Total | `MATCH` | `MISMATCH` | `UNSURE` |
|---|---:|---:|---:|---:|
| English (1–40) | 40 | 39 | 1 | 0 |
| Spanish (41–75) | 35 | 29 | 6 | 0 |
| Tamil (76–100) | 25 | 11 | 13 | 1 |
| **Total** | **100** | **79** | **20** | **1** |

---

## 2. Full 100-Song Verification Table

### 2.1 English Songs (1–40)

| id | Title | Artist | Seed Len | Source Len | Seed Vocals | Source Vocals / Notes | Result | Source |
|---:|---|---|---|---|---|---|---|---|
| 1 | Blinding Lights | The Weeknd | 3:20 | 3:22 | male | male (The Weeknd) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKidupAQS5w4BpBGCF2WCr93K7HH0ZivEWaPzWBLoBlKuIJ3gODrtAtfZSZrFY73AlqpJchhZbsuq7LMhbeQ5YYiPJx6GLEZ6OsNT1ITaXROky5nRwX95Oow_rm6lhCvfOcQ==) |
| 2 | Save Your Tears | The Weeknd | 3:35 | 3:35 / 3:37 | male | male (The Weeknd) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFcZgtQj6QKSc4JA5nN5sf52NwOOD36w6GQ8AvQSSQLCRfBOu1JZo18Y1QIjK4ghzC5B8i23JLk4N7DMBqDrfKTysJ7XOw4PJvYPqYJrWQnTsQyHWSNGDOKx-vm3PADsr_UEA==) |
| 3 | Starboy | The Weeknd | 3:50 | 3:50 | male | male (The Weeknd; feat. Daft Punk) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFAC6DR6_4TtrQCn8LOEXiYyJgR-Dai0Y6Kka1bw_rssyaFFi0Lq5DOmI0c4KjgZhOjhoTRGU_2w33C2sGXTi1YQjFVhFBTfsYl9xokOx6JozldStSXV8PaShtk-dm4fm89) |
| 4 | Levitating | Dua Lipa | 3:23 | 3:23 | female | female (Dua Lipa) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE5hPgy98i7ZI9O5TphnEt7cf2jYGNU2pO9KonCHt8R81OSrG2E9PmGZ2K_8RLDOmCa1l1vIe837B_8gDRbdogCbYohpNot7IMbBP1W04eYlyb92x93wDbRKswPjhLpqDwfto9W5w==) |
| 5 | Don't Start Now | Dua Lipa | 3:03 | 3:03 | female | female (Dua Lipa) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHs1VT5gF9I7V3AKMj0jBWz8eF5Fy1i9C4Gyuj6eug6wo1_SUljhiNH_NhZH49-Mx4mNgAtBFDU2wu7hogewnhV5C9-MH9fMrYN1PQJwffpEcZnrhROje7r8H6NlEPuiNEI_kEWAg==) |
| 6 | Shape of You | Ed Sheeran | 3:53 | 3:54 | male | male (Ed Sheeran) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGi_Xr5hTJpT_5yOaP5mKxTpz4uWflE7iHSEj1Wxn-PEsF-uzHJq_QrsAvOEG0HxCLzi_Ky0l9xyquqGDtrN2xipDxZAO0iUDvoq3anACDnj5TSnLT-amIeEiavkCfpHw==) |
| 7 | Perfect | Ed Sheeran | 4:23 | 4:23 | male | male (Ed Sheeran) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG_In44_2Bn8I6oVRxxCWVJi6GyykXLFcI_9779zrlIaIEQwrFLBBxz73B712b9J4VF4HNHoyP4NwEet-cxdsJByKpuzLRF-XrP3rBa9WLxrv9kaxYZWM3NBXlopG1ZbM0PWGgQAPNV6NcAgko=) |
| 8 | Photograph | Ed Sheeran | 4:18 | 4:19 | male | male (Ed Sheeran) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFnVfJBagV1o29AI52wjZMicyzw6zqWGs1jt1i-L3YL_yV9TvCheUgBByHhAwuIojw-TahHF3wfklYbTLg57hKaPyMoSE5mZXUiE7Wa2ut1Y4gLoq_kmRhiX8xpTNe9wIm5zOFuh_s7eysMXk6sRXM=) |
| 9 | Bad Guy | Billie Eilish | 3:14 | 3:14 | female | female (Billie Eilish) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG1-M3yf3Ud4J9BVhrjl5aGNQZXwTfi1AazFxRxi6UgH-R5vc8iYvBGuRurdAN3XZ6fKQRDCSWjK_bULar-u82x8qXwAN5DjHWGluDKv9yPXzGah7ovzmzAGW2uC1xwUxd_bs59FvcbHru8bdrmpZfg) |
| 10 | Ocean Eyes | Billie Eilish | 3:20 | 3:20 | female | female (Billie Eilish) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGS-c08mwTAQGYfWuspRO2iSq1vemsQAQdIK7AIEcp-Xmpq0LXofV_6ha4OWMC3KKf3U1OEk2jKBdGZO-eY3Cdc5XWErvvO2A26hNTG5iRhpNAOzZNwBvsGrTWZHGDf3kur6t9cyQ==) |
| 11 | Someone Like You | Adele | 4:45 | 4:45 | female | female (Adele) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-03lJ6dC3yvd-mcUOsox7LAgqWuO7nrgQIZVhlDLTcgSY7dy0w1XImOWPifSJdTTPbcrKv_OmQ4Lpi9yKVP4MiblmALAZRdSJcQwVJjeYQZg3pMnyOht5DlU07gyXFF1doy2JEx8mr55HQ4lTU3lkCQ==) |
| 12 | Rolling in the Deep | Adele | 3:48 | 3:48 | female | female (Adele) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGHW8geRriH6AWIW7LdIQXjAY6M3Zo4Pbyg0RDJdWCFoIyoiBd25PDWeg1PNPSzFlX1n_CCqHAF3H_cpfhlTq9aEP28V_Q40YondEDZSD4K1SOOdO9-pCcxHqMuEoIqur4K_bEDQvjN) |
| 13 | Billie Jean | Michael Jackson | 4:54 | 4:57 / 4:52 | male | male (Michael Jackson) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHhVlx5VTbjvgSqI-SxuESgKlkFzyVGTApbKKHAt2RvrK8jQdczZVvyRmGLjbIo3tOKWxjUVDKVttvdDxEkDT2xs5pHXpfqCyRPP17YvGZ1pMm94Zste_I1hc0QyPJ1dg==) |
| 14 | Beat It | Michael Jackson | 4:18 | 4:18 | male | male (Michael Jackson) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFE4TwsY2qWJ9Ug-ouPr94-gHG2aweapSmOpo7QP8YPfm4N4u8YCibMJJ_EmFbgjZ_g2noMG9IjdQOHXkiTQYf5CFpYEJ1Ncn9zbwE5XmRQ5zW0FAtoqv4gQDgw) |
| 15 | Dreams | Fleetwood Mac | 4:17 | 4:14 / 4:17 | female | female lead (Stevie Nicks) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHVYtPLBeXRQHZGjIqueGeUo4W3iiV6vPAPdVBF8BUGF32jMWg7jPGNKnpazyRYeD4JtDTwQQO-IK0B5oa4Ispj4YK222YfyFt8aswsi9R4LrqmZBo5dVdVwEl7yRmxgOKNA2oIz3B28tgICxGy8Gs=) |
| 16 | Go Your Own Way | Fleetwood Mac | 3:43 | 3:43 | male | male lead (Lindsey Buckingham) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQENneA1ilb-F83rAsGki44opb4MJkn5F4EareNamklDNCh9DACV1H--F-eALKErta_Lvy9qpWvzjYSz0yz4RSfyks5M0QDlcxURTlaXtWR19gRVqrwjEi0RjENd99_Ynt17l3U=) |
| 17 | Do I Wanna Know? | Arctic Monkeys | 4:32 | 4:33 | male | male (Alex Turner) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE4LeaErHm_HQfYdePDy-iKr_39vpI6txVhvVrR53YFSitmam_ZVCHBDfVNKBZvjV0AtcA1YaSPcMl6kcqKYw3tInzgYe6Zze9G1zM1WKdfcd0l8zLRaG_Hdp7Zzrifa6E2Yu_3bQ==) |
| 18 | R U Mine? | Arctic Monkeys | 3:22 | 3:20 | male | male (Alex Turner) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF0LBCJFgbJXz6EbZlaxhyY2jM5qNe0CnJ1LIN7jrBOkgr0P0cY0bZvXvP_gOnWiviIHblM-guw7CpCxtB1egGW9dtCdbdQHYSLMImAFkfPX0SuZHgca-I_FuzI6euN) |
| 19 | Sunflower | Post Malone and Swae Lee | 2:38 | 2:38 | duet | duet (Post Malone & Swae Lee) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGAxQsNQAhO_y6Jf5HHOJEs6Cw4lB6ZRchGDqnUrMkxSU-tCtsIdeBSyGbI4TzeburDg14o9D8NjNSnZA1MJCy3LEMaT5hozQgPsXQaxoiLwwpQkRZclZ11tgJqSIXnRozEh_2Zar740slH9UZ02HyaGk6m_319k_f-yW6K0Q==) |
| 20 | Circles | Post Malone | 3:35 | 3:35 | male | male (Post Malone) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFCtvc7_WkmIAOA2PCiwwssY2AP657ttXGNAo8NnGrcKT7JfQt-efWp2C-jbYo1GA7srWGuBmC7ecZpiBxNH8Vt0Y2DePZyzbMRrpCNUwl4OLuF_o_U8GNhmUHbPdG5RE7omdMPi6FCOA2Zc0ewdQ==) |
| 21 | HUMBLE. | Kendrick Lamar | 2:57 | 2:57 | male | male (Kendrick Lamar) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH0qtdPlpz46_EqD0YGA0mzqlXcEbltUBh83A7uAaM8DAvJ6uOoYoexvnRW5vSnVJ-OKrGz2_3PAIfWHMnvgImuhh1gGEwV7NCpDaDSX6pUYtVS5zxhECLE9jpA3pNiUaHK) |
| 22 | Lose Yourself | Eminem | 5:26 | 5:26 (single) / 5:20 (album) | male | male (Eminem) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtTbC0jP3D4bkbMQ6PVOgUDAwyg_1moy0JG-zv2PaVOFMqxj7oKvClDHhHxJklX2Bi1FxM_K5Yg2cDwgTLE9e_3gl43opVuP1BXxScLGglp7gZaqrqMrmb_LzYDKW1KtlH) |
| 23 | SICKO MODE | Travis Scott | 5:12 | 5:12 | male | **group** (Travis Scott + uncredited Drake, Swae Lee, Big Hawk) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEBPM3Qb0MT6GuMlyp2klLXZQVN3z4GUVSVZtBZLsECmKgmARrBKTLPAWWwe_AQtNXG0fIQ3cso2MTQ8pXc7uZrTZMFJRENaDIP2PbOZ5bvNP89Da2KmsyfPVe_o48=) |
| 24 | Mr. Brightside | The Killers | 3:42 | 3:43 | male | male lead (Brandon Flowers) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHZIK4pLR-dkXTyNdJq0WFJcpx__-n1kkAMobkWEYhffQD592OdwKhcGVeydPxQt86pdW5MpQn2WtwpxVevSSphI9HS-TdQTiSydcR7qo7jwX-saQxBMiWaLUwhWn_ZiCCI) |
| 25 | Yellow | Coldplay | 4:26 | 4:29 | male | male (Chris Martin) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGboEmSzGE1G3E9Kj802Vg3npaHq4K4m38_EaYwRUBhjsKjfueBurqXkWzojGxECzT2YP0DosqIMbw1VwRWN7tyrWBgs-ykQZlARYZHAnUECWOl0GUDuKUbC9swvn9-XOSeD6X4AsFb2Gc=) |
| 26 | Fix You | Coldplay | 4:55 | 4:54 | male | male (Chris Martin) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG9A1_DN2bGqCnI9Rc1Q_3UuALviyVHXNBDhWJQVCvznlBfjj3Sev2z-4VX9RxgU3MeOY7Hord6cwKiF1Vnk_KlJxMAWMiKKZoAMySmWzFEaAzareDQ2QVlTDA=) |
| 27 | Bohemian Rhapsody | Queen | 5:54 | 5:55 | group | group (Freddie Mercury, Brian May, Roger Taylor multi-tracked) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHQoMzjBy1wDP85HiODZCMaxlGSZtU_j6TtINHPu5rdSJH7xucR4BtDTlOMTkMqrWsT-bRHzvYgRerTV5LKnVArLtvVF8CF7wlTF2_V-qE8Mt6quxCOIi2Og9odIQxQXo9FvTSyJg==) |
| 28 | Another One Bites the Dust | Queen | 3:35 | 3:35 | male | male (Freddie Mercury) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXKDxEasmi-z3B86Ux6XLscKrGBaME9bXwJw6heKib-_Jqx7CYdKGlp0B-BmhpH82PgnSp4Ju0zEqOU6Tr6xE9epcmsLomfzmUKUNQ5WlyzvuFBd1XMqaLgPNLjcg6soLjBo302LWNAuKmefC7dw==) |
| 29 | Get Lucky | Daft Punk | 6:09 | 6:09 (album) | male | male (Pharrell Williams + Daft Punk vocoder; official credit feat. Pharrell Williams & Nile Rodgers) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGgklbv1YulgWOa_OboepsDr_hW5SVbiNtfljHFVSwdEilpmTVKk-CeZryP2wrH66REQi8TRv6RfZz3walCYnMMDouhqpunO7apbc6dAE7Ii8qJshbwEHa-S1tWxvgjKeRIF-u2gpVdw45TGIv1sg==) |
| 30 | Uptown Funk | Mark Ronson and Bruno Mars | 4:30 | 4:30 | male | male (Bruno Mars) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGv54RL9pOW9HNur24coV-pTc_3v14WtUdTWjVxnxtYYCX0sYWGP-6XlzHU1TZYkSt-UazwRG_oAyqZGc79DgC4HI6_jYoD16M5riez9F0948gw-5-EjEEzgk3icDiQ) |
| 31 | Heat Waves | Glass Animals | 3:59 | 3:58 | male | male (Dave Bayley) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHjqFjA758L7AkxxJPWYj_JkO4r1ATCMtKs5H634g-kS0e_VSfcFKPg5WiNol7wurF_mPflkPeW_-jn3F5VqM17x4BFxkhK3NNVK2DHbN_xh4klKS7lkX9R6G3kvh58vqau) |
| 32 | As It Was | Harry Styles | 2:47 | 2:47 | male | male (Harry Styles) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFjLV7rUijl92f72MWHSY6ha7ztHD_HUba84CCf2OmhUs6onsbTmhYCsOKldPRK0YCwRrwJ6eUMW4xv7Rs_dBrLRXO8itLcKkLN79lQkZgGrbt3AIGAtA9btBq2Uw==) |
| 33 | drivers license | Olivia Rodrigo | 4:02 | 4:02 | female | female (Olivia Rodrigo) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG6f9P5PjZiSEZqTAv-1MwCe0CD34nFJUXdTM7lHlf80BogSlX0WbBK7IvK78d2vY7xrzRakyRngD77NBxVIvezOUKHL_zpTY90QqmVt8rPWHiTUhDeEbB54dCszYsVbedzp_dRwGcXJpVO) |
| 34 | good 4 u | Olivia Rodrigo | 2:58 | 2:58 | female | female (Olivia Rodrigo) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEVDFRsXxGlQQ0DkqL_JG342v7HJdeJC8QM3kI4Jm7Hytadq7zFGaIueph7DLkKPcS_LirsVkQd8mNpYUX9c6guGurjXoAadozj-9AP-VlDosp0-frciZaEm9MxMg==) |
| 35 | Love Story | Taylor Swift | 3:55 | 3:55 | female | female (Taylor Swift) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHWBArTRpvV6hh58S72FN0gTyl-1hm6Au7dfTmVtElCa12k5F0GmGP4lHfDDnaW-TKLrDwtKOiQCmAg90BBix4slwybwG9IwT6mzpjfQqANG14DuxTvGJFF3D3gvw9MxUjN-kcQcqT-zSgB7F4ksX99uA==) |
| 36 | Love Story (Taylor's Version) | Taylor Swift | 3:56 | 3:55 | female | female (Taylor Swift) | `MATCH` | [Fandom / Wiki](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFNCsPf8K0c0497tSoCxXA0OnRqzp-hqxH1mO3nMPDnKf7TIx7EaPwOaRa3yU0ClPcuxHiUpULjSQ50-iHfHKDfXooVWjEXjmq0I9HXQ_S6rs-5USC8NxZzOhUOhS9I-9ccREuk) |
| 37 | Cruel Summer | Taylor Swift | 2:58 | 2:58 | female | female (Taylor Swift) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHtGEbuSu2bD4Uszt0tli8qCk3x6gvDtIxcfkVvZ8byTomtmFP5afEJ7sRYB94HQQfW7gvwn27Sa4SYCHo0TQF8u6WQ4NK5Eoc8nkCgUrdiGWFzZenEAuLG6xwhBZ1Shb0mfUiuEkyRh0z8eM_KVKrCq9ek) |
| 38 | Riders on the Storm | The Doors | 7:14 | 7:14 | male | male (Jim Morrison) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGNdPyVbBBSphjuUB1vEk99cEcKZ2h74rZv8TCgcHPzRSN7HZFr7ELZc2n47awCMUuNkG2jrk257Or05LUI1WNa9n6jkGRuO5rpabDTjzK0ossjJ6d1fF6HZ_8veVlKUqnVPC35ld4=) |
| 39 | Midnight City | M83 | 4:04 | 4:03 / 4:04 | male | male (Anthony Gonzalez) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEbkWTs1NDoAaJQKgyNCoIZJSgdp9PbnEc-mnHIW2i1yr1XlQjXmYhv27CrZBf8iv0fKb5hPxeWnbfm9d-Km5YfwzIsDhB-Wimotxx9xQA5ndAqG9GHCdBjuqSzMkxds7w=) |
| 40 | The Night We Met | Lord Huron | 3:28 | 3:28 | male | male (Ben Schneider) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFKT6vyajAnWYN3NpfZP0F3dyXD2Nex8bckSrCmX3WIZIE8JlCrWraNvQ_mlNAUlIA-rd_W1YL6vu05_CeWaJI6WagODQg4qFytTSR0Om3AzKseM3d16Wf6Te73zeyGI6pj-CUn) |

### 2.2 Spanish Songs (41–75)

| id | Title | Artist | Seed Len | Source Len | Seed Vocals | Source Vocals / Language Notes | Result | Source |
|---:|---|---|---|---|---|---|---|---|
| 41 | Despacito | Luis Fonsi and Daddy Yankee | 3:49 | 3:47 (orig) / 3:48 (remix) | duet | duet (Luis Fonsi & Daddy Yankee), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF9BC41901WkpdFpcbjEoENteQn2oULf3rRhPrPUgg7noD2eZyY2l3E1wIpe7ni6SN_8g-jsqtPeDvFyirwKnlqPGFcpBY6YOhqk5MjjKE2ZJpWobso3QwZZ__a1dU=) |
| 42 | Gasolina | Daddy Yankee | 3:13 | 3:12 | male | male lead (Daddy Yankee; uncredited female hook by Glory), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHw5rhvG43fBWPAVg1k6l0ZWpCY35OObSSJCg47FR95ytl9zf0rgpzs5co8AgEvLjPGBzP4qZdQp3f8cN58yUSzQ3FfsfpxM9GEMfXWdnFDSPVJGUf5ogqrD73PVA==) |
| 43 | Tití Me Preguntó | Bad Bunny | 4:03 | 4:05 | male | male (Bad Bunny), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFZPweCCkh3qCCb85Rr5W54JbP4-RTs6fXVFunk0-rAeVXCsweUd3mH0VaD-SD75L1Blx44cTaas6SVxXuuf31x24ZqH4SaOqvo_sOrDhf2K_oe-vgdVuW39oeCJkXSRMz210Wp0pUfKTfWS3WRPQ==) |
| 44 | Me Porto Bonito | Bad Bunny and Chencho Corleone | 2:58 | 2:58 | duet | duet (Bad Bunny & Chencho Corleone), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFQtBABsKzMLLvVaqLL5U2v0WuJE_FFzo_C7ZXxSmOXKOT5sO6yMkfchmPUzJAVlsrWrV5TVUc6-NWhYFs2PuiuxeGOhD33v5IgUuaedxCjQ_1vKoWDRRNBFYKVdsruenvmOzM=) |
| 45 | Ojitos Lindos | Bad Bunny and Bomba Estéreo | 4:18 | 4:18 | duet | duet (Bad Bunny & Liliana Saumet), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFmXe8Ar897l3r8c6lWF5c3qMlJ6dzvqeMAUF02fJ3pY-kMhbk1rRZfzcBHITzAYpi3BYSkKpiWJ1XRFBB7pQ2icLEsQYRnAdiR0PZkLrSW31Zm2trnW8pOengab5REwbyP) |
| 46 | Dákiti | Bad Bunny and Jhayco | 3:25 | 3:25 | duet | duet (Bad Bunny & Jhayco), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQENYCHV43510ye4vDIIv-0U0xP-GUXP8YvKOWRlifDS4gNaDG2j-cdz5EgZD2s9uBb6TZehRpoJ3QMfZixCBXPcMUDE74mxgEc8BKk-6Pxn8RbVeWRz4B473A==) |
| 47 | Callaíta | Bad Bunny | 4:11 | 4:11 | male | male (Bad Bunny; credited with Tainy), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGRJPPw-plpIiSZ3CnGxIvsw0jKW-PwyeZgcD4UEdrz05gtHlANQKk-t0aQSx84nkLkKKxRZPLP38TfaQ41ZJl5_qHjR8xcR_U29OxDGn9HvdfzE_cPKUxecUcoR65gn3A=) |
| 48 | Mi Gente | J Balvin and Willy William | 3:09 | 3:09 | duet | duet (J Balvin & Willy William), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFGQP0rc_ecXgeoCAhtko6fCUwVcITk6tt0aTl1aw2is4Wh7ucWrnSsBwgP8D8YodnWSv4H0CTAgdNGmNlN_QoWVs43MV0lDjHh1WKPL6KDv7Y3skDAM4AbKTls) |
| 49 | Ginza | J Balvin | 2:51 | 2:49 | male | male (J Balvin), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH0wkOVAIp7EreSbwwTj0ipLiJvv290xhQ4yPodvNA1qP9bZcPwWA6xRLTcrWGfN0scH8GlFK5buDal0GfYa7INcICdJ1AD-BaLaHruv36m5j9I5GIkKMLFDyxn3NTPhw==) |
| 50 | Danza Kuduro | Don Omar and Lucenzo | 3:19 | 3:19 | duet | duet (Don Omar & Lucenzo), **Spanish + Portuguese** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-7Tah5UOPR8NHuSmpn7mkNSmt395nF_vRSGDgG79mWtd9I9cAZdrkFCeFHv8wUcHj1IjwKMryFp6cW0Ggda_13KZOreHhS0qKVklRu7xJlJV5h1Evm5kpfC46r2pwt1s=) |
| 51 | Hawái | Maluma | 3:20 | 3:20 | male | male (Maluma), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFg0RCxrPS0hZ-wTrz3wMkXQKbK6xzg3_Su0-MWqe6KKFcI1YNqVkihGPMWobSl6zNRdoE3oPP-0sDROESI6ZusAwOfxGxnlfoeOuyeC_nvvDQNVKm1V47oAG59qGxFR6NUk_5ULA==) |
| 52 | Felices los 4 | Maluma | 3:50 | 3:50 | male | male (Maluma), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE0bQ3BfzOyu3ZsNrEL-qRi2XtfyD7db2CtWTF8Os4n1U_nyKH6VHPs87TH2upjrilxdI0Rf3rNtpH3tQVF_Zw2_S9mrMb0_8J3tcFxuxg3f2IswHYG0uKhKGeAlcslRrhC) |
| 53 | Tusa | Karol G and Nicki Minaj | 3:20 | 3:20 | duet | duet (Karol G & Nicki Minaj), **Spanish + English** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQENKg_FSfSYYWAN5NfrhsA1kRlNZbJUORP8jyNAxhFo-SUn4k8J59Wax65AauBlC1D_GdvceFr82bTnwRnY3_sC_OgJM5ZY3bV4ebYGWH7eEtEEsJAdyF4sXR8nHxJ2Lg==) |
| 54 | Provenza | Karol G | 3:30 | 3:30 | female | female (Karol G), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGf0K7qIdAebz0PolUrYiASxKcSuqtEo-fXGcj65VEDPjv-MqQTQHxYBkJzVmWbzFhT6gb0WNu3ZrT6tqmBxNRGE2NQErugGQXAV2Cx8l8I0LOWlmvoVq3RKePy8Ml7xOHyCss=) |
| 55 | Bichota | Karol G | 2:58 | 2:58 | female | female (Karol G), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFBwHP7AVJLI5pHY37bPO_F9lmipF1TvSAd-YR5n4ZWbSI7v1nJvDm6PPQCaVWaBeut9iVMU1Zsydme9I5YdYx9_eKSPO1_q-TwZ-KAPeHbt4HIGB9naiJ1bckz) |
| 56 | Pepas | Farruko | 4:47 | 4:47 | male | male (Farruko), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFZ29oIbbLPHlaKUJemyxFTYvfqjLlYaf1gyleTfASZgcakOcnCJr0mr869JdThhovWKmPzrZmBOZ_rQC2ljJAFUjHgJrlfgN12s5VdTZ2TygnS2Urpdy5z6g==) |
| 57 | Taki Taki | DJ Snake with Selena Gomez, Ozuna and Cardi B | 3:32 | 3:32 | group | group (Ozuna, Selena Gomez, Cardi B), **Spanish + English** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbOzm6D60eBcAXOB0H-j3bKZxXd5WvHvw-dYwX9QIaTPYRzm1AFmQ_MtJ-SiTR6FgCtgB_IyEHCY6oOVMC1sgQ-JvcURG4bagm-_lcpOTRN01jQDUGVLUtyc0IliI=) |
| 58 | La Camisa Negra | Juanes | 3:36 | 3:36 | male | male (Juanes), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHb8tCQxyWTkBBpBIdPKhXoEcvepMpaQwbFQZD3z2pDnBTiDjz5RX7TyocQQxOzMTjTcg8XZNZVgBOY61xh85OPw2zf1143GkLruDRhE_sKHKxvWvwWqHD7RPp1x7PXqE-N8zA=) |
| 59 | A Dios le Pido | Juanes | 3:25 | 3:25 | male | male (Juanes), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGJLQ1bAkSkYfCHiF0omboa3aWCaHArd-d-vya9IUzx3_OToErgaLdwJ8PFTQ7z5y6oQH-FHNuwywQBEasE6bM9nxL_MjBa1pU507o8SG2HvlZcObtezkHsLUSgtr-HUsjlHw==) |
| 60 | Corazón Partío | Alejandro Sanz | 5:46 | 5:46 | male | male (Alejandro Sanz), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGxxbv3jyEaGmZazXQQMQtgJG7Uuz6IJ9AKUSEc9qAgs3oZYllUxDdnXVJjfoThmy3JzWselY31OkssJDER3x_D1rrQCYUZCteKy4meuTHzC73oN3Ihk7Nig8Z-fLluGdjLCwCAq5pIlgFt9w==) |
| 61 | Rayando el Sol | Maná | 4:10 | 4:10 (album) / 4:32 (single) | male | male (Fher Olvera), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGEC_wqg5cfQLPpwaL-xUCaiNbm6YEh0q-zVAFer3HDf4AOhLIxiv7sBkvat9QdzaTdcTXSQNi1zooMD9IkhLwHXbVPSZ1RCVZ39_uz9MMA65-6yeslBHujIPtnsyxYaQDr5A==) |
| 62 | En el Muelle de San Blás | Maná | 5:53 | 5:51 | male | **Title spelling:** `"En el Muelle de San Blas"` (no accent on `Blas`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFFtw04p9ILx80fvBNYHdstWFrTosjuec1NKQXp1JlZ0B6HvwADDcwIlsN1sL50V5i7P5UBVw5enwbDOKlS3_BDuYHuR94_-070AIpURj0iuLlriv2MRC-5BTMaKpCnTLBPodWJbdktEGtpXoc=) |
| 63 | De Música Ligera | Soda Stereo | 3:32 | 3:33 | male | male (Gustavo Cerati), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHXPSphL0sUbaAzm6C3-3pGxcpVHfUZ3CMVo2MnFabBoFy0pdZO5tBfFEotHSIpG4Ojko_hfI2NnCrN5Xqi3dEU8BcI_Cxf2TOqeD7taI3EQwnysIp3z6c4g0v2GfFpXg7PWdvM_TsjMA==) |
| 64 | Lamento Boliviano | Enanitos Verdes | 3:42 | 3:45 | male | male (Marciano Cantero), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHjXaQ9FWhKKANJuwCeCFGt47dxeLT4qrJLjOCg8fANA9c4qKE6C6-1RPV7BUPBBeolsugmuzlAUUazcJ0sIZ4xhMgf6NMsQGbRrC4_ub07u7yQosry-u6lN88Ihm-xIzJn9lAs) |
| 65 | Eres | Café Tacvba | 4:30 | 4:27 / 4:28 | male | male (Emmanuel del Real), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFW2XRr0qjhpQ3C33cFp8G1ubGiUvTBt_5JYr9AbaBzTKE1dWWfmLaoRuK1UAlWZ2PQ-ouqt0t0Wk43fGIM2uFbS-IsRDkMQJZYEaxS2iQ6cIlpcu_kKbj0xKOykkBr-y-I2fU-AlkPC-pgyPVOZpeC) |
| 66 | Bidi Bidi Bom Bom | Selena | 3:25 | 3:29 | female | female (Selena), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbJzIY9xz0wQPrVetJUbQFkL74STysBWJsJG8vQqF44heut_g6wZef0-df9Kzo5O7k42b6z-OHNiUTsGItA5zBy6P1YEAB-PQoOiPZQwsp_cQOksxVxtwdSg-eKIuWTnO3Tppo6Q==) |
| 67 | Como la Flor | Selena | 3:06 | 3:02 | female | female (Selena), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEv-hnJw-QHnyMxT0lvcl-Hh-cYzBhbI0yswjF4eHNayCC-hHg_KEw1rLX64JjbEA6h9pFKjDAC_Ui9YxvIdlQnACbmZ7KaMDmw6yM-Kzw0gjRzz7WhDa4UHS8LF-fP2dg=) |
| 68 | Suavemente | Elvis Crespo | 4:27 | 4:27 | male | male (Elvis Crespo), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGUPY2S4I9sNrtdl4bHNdIK1bQcB5ZD3eb6T0JLaNQFF3sA9--IvcEFb7K3jSRBO_olRj0Z9p8J1RKI-MjdoOiuQUpf95Om-Z1BnO0COGe0TjoRJRTEu69LA2qHIdHlLrzhN24qGWp6bnVMoVY4lVPW3w==) |
| 69 | Vivir Mi Vida | Marc Anthony | 4:12 | 4:15 | male | male (Marc Anthony), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGXSAVpnpaqE9tb1xqObedFRL6fdk0Vf1qojVLsGATcjs0ELAXjJ8mtxlOOYR_moGYO8tr6joopM7EL7sYl6Mp7jn35af3Sxz40k11fXd5-0wxPM72TTOs_o8VGJ4DEROFl7kwUW5PFJrTRuA==) |
| 70 | La Bicicleta | Carlos Vives and Shakira | 3:47 | 3:47 | duet | duet (Carlos Vives & Shakira), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFn8__5jTzeTIQnUkI7Hf8TfXfd72FN1sgtDzfyn2V02HflNVrKgRDgbJPHHytv9-XxzQlydmZOf0xSAswBMl5Orn-TGbvV2VRn1kfpITeqdxyCL1dE2yNTCP7g5OuPijA=) |
| 71 | Antología | Shakira | 4:17 | 4:14 / 4:18 | female | female (Shakira), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFR4GzxXuEuRaquOlOlkggr3RlcndOCS1DzIy22qkbI7HUPnRFwbX3utDOCAMly4MdP0J3vJzuOa2fY1UApn1br_mK0fopJ7jtwg927ptrahScJLAs4y2eNZmNFcdgHyByRlDuj37p0jdY=) |
| 72 | Bésame Mucho | Luis Miguel | 5:01 | **5:26** | male | **Duration off by 25s** (`301s` vs `326s`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGKzme1peCu5Em9kAvcJ4yPkQcAkPBVDiaA4iAH0xB_EuL85SlGwtt8h7bX152rYLdotZnIHDRrjR-rL1EpZ_bWeZYIyPsN0C-AL7qmIrfnCdxKAANZaEoDXyoJi5yy2McbMKjMpQ==) |
| 73 | Amorfoda | Bad Bunny | 2:33 | 2:33 | male | male (Bad Bunny), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH-jsI3HI8y1AJsl6OginL1MUm7RO5-bYXBVntoUCv8YLXYtuiWHUff9oLvLSnEJI_0VUkDSipGPifGLIi2jOFWNUZSSI4oRuvKkhIdDJSjls3PJ3ru9k2KpgIm) |
| 74 | Con Altura | Rosalía and J Balvin | 2:41 | 2:41 | duet | duet (Rosalía & J Balvin, feat. El Guincho), Spanish | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHpeGN4oAk3hPtzaVToxSQf6c4UkQNLDmiHAbzeakD_KUybAmv0LVzzd2ZV-XtEQF-x1MVlQIcLv1MLn_h13vbw_VxDxfzDB9C70guXq8I3dF_mANgVoDQzKJBBXSjk) |
| 75 | Hasta que Te Conocí | Juan Gabriel | 7:00 | **7:14 / 7:30** | male | **Duration off by 14–30s** (`420s` vs `434s` album / `450s` single) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFatgWT_XnMbeS3OC1BJOvZYFGQ23jQcqV8VNMY4e094PAATjtJpTta_sCYEeg8ZnO6XvZSjtYxj5y9jqS7sDMjSBCqIuf13MXHiB87ajllDnAFfku8dzU6p5p_teVbQ7E=) |

### 2.3 Tamil Songs (76–100) — Composer Checked as `artist`

| id | Title | Composer / Artist | Seed Len | Source Len | Seed Vocals | Verified Singers & Notes | Result | Source |
|---:|---|---|---|---|---|---|---|---|
| 76 | Why This Kolaveri Di | Anirudh Ravichander | 4:19 | 4:21 | male | Composer match (*3*); singer: Dhanush (`male`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHUuvt5GoGD0Mt97HFiaYGoq5KLVQ2HwoxQf6VvzGxxfpNUo5sj4AwdKd46UiGn62HdXc3TltZ9cUSjEl7B0xdTGnQalunoIm86ODgkevvYDMJ8ta-5J7xirq3KB2Obc6UuKCpnUoeQ) |
| 77 | Vaseegara | Harris Jayaraj | 5:00 | 4:59 | female | Composer match (*Minnale*); singer: Bombay Jayashri (`female`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHGv1THYpY2DnvCd3Wdv1qscxlQj0jLExGeOz3667c65J4D6U3g4OMh1hbMnHwq-1KJV5mcaK9Dx6zDwBHh6d-ZlCUzEXwYM33dpofRO-AKEj6seXU18Ihu38N59fEvb833dtJnt31PMA==) |
| 78 | New York Nagaram | A. R. Rahman | 6:20 | 6:19 | male | Composer match (*Sillunu Oru Kaadhal*); singer: A. R. Rahman (`male`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFu9zSDs-iGZ3iGIDaHgA05SiWzlIGnapCzzqYZxWoakpKudSKF8EQLVw4UP4TdutIhlGDVLJyq3FMLqAi_OR4hYDkjUBD4p7VZ5hxFCAHDMDU-B6zn37dFtP8Ah2bjEmsP353ihdC-) |
| 79 | Munbe Vaa | A. R. Rahman | 5:58 | 5:59 | duet | Composer match (*Sillunu Oru Kaadhal*); singers: Shreya Ghoshal, Naresh Iyer (`duet`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFu9zSDs-iGZ3iGIDaHgA05SiWzlIGnapCzzqYZxWoakpKudSKF8EQLVw4UP4TdutIhlGDVLJyq3FMLqAi_OR4hYDkjUBD4p7VZ5hxFCAHDMDU-B6zn37dFtP8Ah2bjEmsP353ihdC-) |
| 80 | Hosanna | A. R. Rahman | 5:30 | 5:30 | male | Composer match (*VTV*); **vocals mismatch:** Vijay Prakash, Suzanne D'Mello & Blaaze (`group`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF8H7sUVh-A7FrkWt2HWJBvt1OO1Fv3vEPxxvf6QCX-3ZxyZbZXf2nCICWeEOpPd16N-M-gia-Gu-0jijolmURWmWnhDxfhZYkWW_VwPc3GB3q64zoELgv6MIN0QldRS9HUfTwnnpO1L29gvvMBs7yXAe3GWNR49Rc=) |
| 81 | Omana Penne | A. R. Rahman | 5:00 | **5:44** (5:30–5:33 digital) | duet | Composer match (*VTV*); singers: Benny Dayal, Kalyani Menon (`duet`); **duration off by 30–44s** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF8H7sUVh-A7FrkWt2HWJBvt1OO1Fv3vEPxxvf6QCX-3ZxyZbZXf2nCICWeEOpPd16N-M-gia-Gu-0jijolmURWmWnhDxfhZYkWW_VwPc3GB3q64zoELgv6MIN0QldRS9HUfTwnnpO1L29gvvMBs7yXAe3GWNR49Rc=) |
| 82 | Mannipaaya | A. R. Rahman | 6:35 | 6:36 | duet | Composer match (*VTV*); singers: A. R. Rahman, Shreya Ghoshal (`duet`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF8H7sUVh-A7FrkWt2HWJBvt1OO1Fv3vEPxxvf6QCX-3ZxyZbZXf2nCICWeEOpPd16N-M-gia-Gu-0jijolmURWmWnhDxfhZYkWW_VwPc3GB3q64zoELgv6MIN0QldRS9HUfTwnnpO1L29gvvMBs7yXAe3GWNR49Rc=) |
| 83 | Snehidhane | A. R. Rahman | 6:05 | 6:05 (Pt 1) | female | Composer match (*Alaipayuthey*); **vocals mismatch:** Sadhana Sargam & Srinivas (`duet`) | `MISMATCH` | [MusicBrainz](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG9m0aOUWcWuZF90XwK7-l9tOULN2oRnddXkTJY2vrWJ6-LFc8Bwrxs7Stgkxue-vUPFbUVo4-MXJ8UoLQG0MCCJWBT-5cCeRSgyvbuGGeiD5RUOPsgrftCRtHVO39dFK2pGmQXHHTk9svyRiyV2ebiGSO7QVcuDeSR) |
| 84 | Pachai Nirame | A. R. Rahman | 5:55 | 5:59 | male | Composer match (*Alaipayuthey*); singer: Hariharan (+ backing Clinton Cerejo) | `MATCH` | [MusicBrainz](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG9m0aOUWcWuZF90XwK7-l9tOULN2oRnddXkTJY2vrWJ6-LFc8Bwrxs7Stgkxue-vUPFbUVo4-MXJ8UoLQG0MCCJWBT-5cCeRSgyvbuGGeiD5RUOPsgrftCRtHVO39dFK2pGmQXHHTk9svyRiyV2ebiGSO7QVcuDeSR) |
| 85 | Chinna Chinna Aasai | A. R. Rahman | 4:55 | 4:55 | female | Composer match (*Roja*); singer: Minmini (`female`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHgzmPnnCYTErtNvEkkgiW2hAyiVl24QJ3itiOllfqvtnTTnhra2R7QLy0auL1KYF25RGuRzaHByjReFe2C7iGBkLoPnSTPHVtRZwgA93wcsoCJskJWyphYQpXpGyFWH5HaYj0qXg==) |
| 86 | Kadhal Rojave | A. R. Rahman | 5:00 | 5:03 | male | Composer match (*Roja*); second-source check ([MusicBrainz](https://musicbrainz.org/)) confirms S. P. Balasubrahmanyam on lead vocals with Sujatha Mohan on backing humming/vocals — kept `vocals='male'`, marked `verified=1` per user decision | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHgzmPnnCYTErtNvEkkgiW2hAyiVl24QJ3itiOllfqvtnTTnhra2R7QLy0auL1KYF25RGuRzaHByjReFe2C7iGBkLoPnSTPHVtRZwgA93wcsoCJskJWyphYQpXpGyFWH5HaYj0qXg==) / MusicBrainz |
| 87 | Urvasi Urvasi | A. R. Rahman | 5:40 | 5:39 | male | Composer match (*Kaadhalan*); **vocals mismatch:** A. R. Rahman, Suresh Peters & Shahul Hameed (`group`) | `MISMATCH` | [Wikipedia Mirror](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFAL5ArAid4KDxUpeZYPXyfAMP2tJFTf3JHduGkh09rE1LT3bvN1cLPjo6ALdCXufjQjbF0zrNmILRI4iZLu4CHSOd5Rzl9IEuskauLsVnke7dNloryMB_pRsD0xp-j71Z4dkUgN8F0qSP8KaS1XwroDtWuISCA9hoyL02GXGELRZE=) |
| 88 | Mustafa Mustafa | A. R. Rahman | 6:20 | 6:05–6:08 | male | Composer match (*Kadhal Desam*); singer: A. R. Rahman (`male`); duration ~12–15s shorter | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEKvlROCGsgU9-S46vWuV4C3C6o-WflMfYE2abKuiVBJfSXPwGYK0229V-QRsm05AW-bDegn4dh2Iu7sWDTo9bjRl96KMf8fK-ttBE82B-SNlvjlCh2iQFbH1GF8FaVreg=) |
| 89 | Anjali Anjali | A. R. Rahman | 5:30 | **6:17** | duet | Composer match (*Duet*); singers: S. P. Balasubrahmanyam & K. S. Chithra (`duet`); **duration off by 47s** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHqpErsEV4RW57Thdvu2hV5F3eZOjJHwNaHr86o76FG7k2k37tvVVEOv-HuMIH0_xSei019BMwqVL70xvMHoQNh_zgpEBzoB_eoj6oYWLB8Os9rI19tHvb3w8OLLUQ2759siNM=) |
| 90 | Nenjukkul Peidhidum | Harris Jayaraj | 6:05 | 6:09 | male | Composer match (*Vaaranam Aayiram*); **vocals mismatch:** Hariharan, Devan Ekambaram, V. V. Prasanna (`group`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFE2Mp7KPZcfNXwjIcORnsNe1yQZhCJo0zLtQAXolhJBrg0AkFCi-G3ZRlaPX8NlnNQAr_WeMP-Pz-x8KJILa5JOgRgLCkJx-tFYaImwEKHa93ki9pq9ZTu5JiqDqxYz88uLn4l4DqHbkJEh6dv-vfOnQ==) |
| 91 | Kadhaippoma | Leon James | 4:40 | 4:42 | male | Composer match (*Oh My Kadavule*); **vocals mismatch:** Sid Sriram & Sinduri Vishal (`duet`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHJrk3o_boubLRN4mjZgXaU_S0dSZjGG7fEZJP4juVygaBNv4SZpqNNygX9bDUsWkX7qwD48K3ntlxLAszUeY466nCKXL5jEbUtH8jJstjAZts3OwMnYhYOC65DAyfCkmDU) |
| 92 | Kannaana Kanney | D. Imman | 5:30 | **4:29** | male | Composer match (*Viswasam*); singer: Sid Sriram (`male`); **duration off by 61s** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGjcwNpJtDQo2R5Vbd8Rhv-kagzcdBAGCITCQbJaawA28l38LlRoglMolT0ySwnLP6pJqPRcvAn2QhWv-q4d4X3dmpxtYQqpjlAqUUB3p_facpQRFA14zlx8CYRAJZoJLZZ_u5tBns91A==) |
| 93 | Rowdy Baby | Yuvan Shankar Raja | 4:40 | 4:44 | duet | Composer match (*Maari 2*); singers: Dhanush & Dhee (`duet`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHY2jBKFpiYx7dEYd8fJ5NIxpQH3p6miNyMvDIHCo_zaFNGlqvSHNVfokpnl8Qf5_O-OMxY1iG9V5XeRjxsWdO-VAIGpxk7f44RWO6WLvtsuHX0mNNYJuzvds4Hhglg) |
| 94 | Arabic Kuthu | Anirudh Ravichander | 4:40 | 4:40 | duet | Composer match (*Beast*); singers: Anirudh Ravichander & Jonita Gandhi (`duet`) | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFMBLPeC3marNJQwMZHoyMcwapUYZWh-v678rip306vCIGpzq8ZBG7yOVwQnTAlh3VeZFYYBrAYHpMS6QVeM2pnKLDAOUJoUT6GRlWLTYkgkmxoBI7ivgvd9Zuk2SlxH5E=) |
| 95 | Vaathi Coming | Anirudh Ravichander | 3:50 | 3:50 | group | Composer match (*Master*); **vocals mismatch:** Anirudh Ravichander & Gana Balachandar (`duet`) | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE1MCzY5fl5NxqwMdVW7syAJpHr1qcukPL-w0JMgcI5PJ_tHkx0Pqg173r_48fRwbkHabmUJ4oNYAo-MvuMq6ItPKBcJAgKPkepcCRXRiqOovt3OhiLS_1GZ9l3Sfv52VXR) |
| 96 | Aalaporan Thamizhan | A. R. Rahman | 5:50 | 5:48 | group | Composer match (*Mersal*); 4 singers (`group`); **spelling:** `"Aalaporaan Thamizhan"` | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEIWQSm_iqFBg1hoXcUJGwuHVI_5Yg8j9yqxBMbFHl2Cdx0Xc4aGX-_wCeKurcglTxphnHVntqB8d9WMQa4uLW5yEVccqQpfcd-NRk8Va-Z_jLPr_HM9Gf53BqHB2KNH_WtK2gnkVmi) |
| 97 | Kaathalae Kaathalae | Govind Vasantha | 4:00 | **3:13** | duet | Composer match (*96*); singers: Chinmayi & Govind Vasantha (`duet`); **duration off by 47s** | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGti7vn3u0egXVCE-XbwHt7oI2uQrf6Rr2oLqM1YtvqFTXTlae-kGS3JiDFK_sJ_enKfCyS4ItYn87CSrfnqwXPwNZgoZfU0su7gSbcMCfTZ43Mg_3KtpPqtQUflCzizB7yM6QVgaI=) |
| 98 | The Life of Ram | Govind Vasantha | 5:50 | 6:04 *(Jaanu remake)* | male | Composer match (*96*) & singer Pradeep Kumar (`male`); exact Tamil original track duration not confirmed in search result | `UNSURE` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG-9_cP36Ayyxwy1FBiXeRtxnurTWsLhRmljO7n6eBBHLAzE4BRnIH6_C4RJ6i8uSW7XCzPynsKdWgfKlG5YS-3PssEKp0-Mru_KLc6dRPfuhOy9mNviCjBV-2_kt2kuRu6S5DaLPLrgyFbsg==) |
| 99 | Enjoy Enjaami | Dhee and Arivu | 4:40 | 4:39 (streaming) / 5:06 (video) | duet | Non-film single by Dhee ft. Arivu (produced/co-sung by Santhosh Narayanan); streaming duration matches | `MATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHE8NLiC3gR-TePwVjOK6TUjrIKcNkYiyX8l3LQ0v5nxMnGHz8LnZjT8VxcHEn3jTEd6r9eDHunnjR19wit0aXckGOc5bw9LoOUMNpAZc_7rTQfxz7Tkv7p7qYVP9MEQIE=) |
| 100 | Megham Karukatha | Anirudh Ravichander | 4:25 | **4:52** | male | Composer match (*Thiruchitrambalam*); singer: Dhanush (`male`); **duration off by 27s** + spelling `"Megham Karukkatha"` | `MISMATCH` | [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEacDCTrEkD9Eod19aL6r2HC_38ZIb78xv1Yd4u5k-uV21eyEX3KccJOWtHDGBT2F2c0OOzUx5TcdafcJ0XRiSZoVaGkJnZj9SIP3urSr3XeRaO3e62rwWXD0-fJ6DdrQShIfbGvr_uC8S_sAUjMBldit4=) |

---

## 3. Proposed New Songs (F5 — Shown Before Inserting)

Both songs from `PROJECT_STORY.txt` were found and verified with sources. Neither has been inserted into `data/seed.sql` yet:

### 3.1 "The Nights" — Avicii
- **Proposed `id`:** `101`
- **Title:** `The Nights`
- **Artist:** `Avicii`
- **Language:** `english`
- **Duration:** `176` sec (`2:56`)
- **Tempo:** `fast` (126 BPM)
- **Bass:** `high`
- **Vocals:** `male` (uncredited vocals by Nicholas Furlong)
- **Mood:** `happy,energetic`
- **Description:** `Uplifting folktronica and progressive house anthem about living a memorable life.`
- **Sources:** [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFbAfbVbtM4wycq0oFw6if2KJxFYXTgbXbi9TL_yZUOntKjwmGg-b3cAMN2wWXNBjFr_zeHvf3r8_e40EhGl5JzX-GowrTFSbuUlFbYY7lEYfTu5-PGPklRD-GBTOGj), [SongBPM / Tempo](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEUA5CN6XX-OJ7H1qFIccNYAQXAshOwF9DhvrsewdQEoMIAfV5OKPFIBvnpAt1gtoqzKRy6XDjpapw3M6DhfBJqYhyTI_WJbFcbiPKyb-xLQTHZKtfFTBulTV4yd9oxtg==)

### 3.2 "Hukum" — Anirudh Ravichander
- **Proposed `id`:** `102`
- **Title:** `Hukum - Thalaivar Alappara` *(or `Hukum` — please confirm which title you prefer; `Hukum` matches your story prompt directly while `Hukum - Thalaivar Alappara` is the full soundtrack title; either way RapidFuzz partial matching finds `"Hukum"`)*
- **Artist:** `Anirudh Ravichander` (composer and singer, from *Jailer*)
- **Language:** `tamil`
- **Duration:** `207` sec (`3:27`)
- **Tempo:** `fast` (~130–135 BPM)
- **Bass:** `high`
- **Vocals:** `male`
- **Mood:** `energetic,party`
- **Description:** `High-energy Tamil mass anthem with pounding percussion and driving bass.`
- **Sources:** [Wikipedia](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEVTnJ3dKuFiXuHtsqiFpF-5Dqpi1wuq4t12uBn7iH1kVxYtNCHvjiUD04oAi9gUuPXlZhpKgzJvQ9ml6Yu0_FsYAGy5Vg7VRaQ31mQvQhdIEf75b_K2P6csFCFz6I4rtuQxz9_c3Mg8o7QDmCeKG_GU7yKEw6A), [SongBPM](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG_1bJ4tT3X99artNEUDuc9icfHi8XyMbhd-D7nc0_TkYqLi1cPEKmIElSEKmHqt0tA0HxCU4ZaKnTThFIFlceFTHeiV4L4XxygOd0Klk-aRPvYStE4okeRJLWFxG4gcKL_oqJ10owqpzWxGjl90m_bR9GTgrUxmkv8FGTb6JZBIKNBQuwqfVV40-Q33YikW-g=)

*(Note: Adding these 2 songs changes the catalog from 100 to 102 songs — 41 English, 35 Spanish, 26 Tamil — which will require updating `test_catalog_shape`, `test_search_is_parameterised`, `test_embeddings_are_cached`, `test_health_uses_song_count...`, and rebuilding `data/embeddings.sql` after your approval.)*

---

## 4. Recommended Actions: Fix, Remove, or Keep Unverified

### A. Recommended to FIX in `data/seed.sql` (17 songs)
1. **Duration fixes (7 songs — off by 14s to 61s):**
   - `#72` *Bésame Mucho* (Luis Miguel): `301` (`5:01`) → `326` (`5:26`)
   - `#75` *Hasta que Te Conocí* (Juan Gabriel): `420` (`7:00`) → `434` (`7:14`, album version)
   - `#81` *Omana Penne* (A. R. Rahman): `300` (`5:00`) → `344` (`5:44`)
   - `#89` *Anjali Anjali* (A. R. Rahman): `330` (`5:30`) → `377` (`6:17`)
   - `#92` *Kannaana Kanney* (D. Imman): `330` (`5:30`) → `269` (`4:29`)
   - `#97` *Kaathalae Kaathalae* (Govind Vasantha): `240` (`4:00`) → `193` (`3:13`)
   - `#100` *Megham Karukatha* (Anirudh Ravichander): `265` (`4:25`) → `292` (`4:52`)
2. **Vocals tag fixes (7 songs):**
   - `#23` *SICKO MODE* (Travis Scott): `male` → `group` (features Drake, Swae Lee, Big Hawk)
   - `#80` *Hosanna* (A. R. Rahman): `male` → `group` (Vijay Prakash, Suzanne D'Mello, Blaaze)
   - `#83` *Snehidhane* (A. R. Rahman): `female` → `duet` (Sadhana Sargam, Srinivas)
   - `#86` *Kadhal Rojave* (A. R. Rahman): `male` → `duet` (S. P. Balasubrahmanyam, Sujatha Mohan)
   - `#87` *Urvasi Urvasi* (A. R. Rahman): `male` → `group` (A. R. Rahman, Suresh Peters, Shahul Hameed)
   - `#90` *Nenjukkul Peidhidum* (Harris Jayaraj): `male` → `group` (Hariharan, Devan Ekambaram, V. V. Prasanna)
   - `#91` *Kadhaippoma* (Leon James): `male` → `duet` (Sid Sriram, Sinduri Vishal)
   - `#95` *Vaathi Coming* (Anirudh Ravichander): `group` → `duet` (Anirudh Ravichander, Gana Balachandar)
3. **Title spelling fixes (3 songs — note: `#100` also in duration fixes above):**
   - `#62` *En el Muelle de San Blás* → `En el Muelle de San Blas` (no accent on `Blas`)
   - `#96` *Aalaporan Thamizhan* → `Aalaporaan Thamizhan` (official spelling)
   - `#100` *Megham Karukatha* → `Megham Karukkatha` (official spelling)

### B. Recommended to KEEP (with bilingual note) or REMOVE (3 bilingual Spanish-catalog songs)
- `#50` *Danza Kuduro* (Don Omar and Lucenzo): **Spanish + Portuguese** (very popular Latin party track; recommend **KEEP** as `spanish`, or remove if you want strictly monolingual Spanish).
- `#53` *Tusa* (Karol G and Nicki Minaj): **Spanish + English** (recommend **KEEP** as `spanish`).
- `#57` *Taki Taki* (DJ Snake with Selena Gomez, Ozuna and Cardi B): **Spanish + English** (recommend **KEEP** as `spanish`).
*(None of the 100 songs are fake or nonexistent — all 100 are real songs.)*

### C. Recommended to KEEP UNVERIFIED until checked directly (1 song)
- `#98` *The Life of Ram* (Govind Vasantha): Composer and singer confirmed, but search returned the Telugu remake (*Jaanu*) duration (`6:04`) rather than the original Tamil *96* track duration (`5:50` in seed). Keep `verified=0` until you confirm the Tamil track length.

---

## 5. Complete Inventory of Spanish & Tamil Text (Native-Speaker Review List)

### 5.1 App Reply Templates (`backend/messages.py`) — **ALL 34 STRINGS NEED NATIVE-SPEAKER CHECK**
The file header explicitly states: *"The Spanish and Tamil strings were written by an AI and need a native-speaker check."*

#### Spanish (`TEXT["es"]`, 17 templates — Check with Spanish native speaker)
| Key | Current Text | Native Check? |
|---|---|---|
| `greeting` | `Hola, soy {bot}. Dime un momento o un sonido.` | **YES** |
| `preview` | `Vista previa de "{name}": {added} añadidas, {removed} quitadas, {count} canciones, unos {minutes} min. No se guarda hasta que apruebes.` | **YES** (check singular/plural agreement when `1`) |
| `confirm` | `Esto quita canciones que añadiste o gran parte de la lista; necesito tu confirmación.` | **YES** |
| `no_change` | `No cambiaría nada.` | **YES** |
| `refusal` | `Solo puedo ayudar con listas de música, y no escribo letras.` | **YES** |
| `not_found` | `No está en mi catálogo: {items}.` | **YES** (plural `No están` when multiple?) |
| `relaxed` | `Había pocas coincidencias exactas, así que relajé: {items}.` | **YES** (`relajé` + English filter names like `mood`) |
| `step_limit` | `No pude terminar dentro de mi límite de pasos. Prueba algo más corto.` | **YES** |
| `nothing` | `No entendí qué cambiar. Dímelo de otra forma.` | **YES** |
| `approved` | `Guardé "{name}".` | **YES** |
| `discarded` | `Vista previa descartada. Tu lista guardada no cambió.` | **YES** |
| `no_draft` | `No hay ninguna vista previa.` | **YES** |
| `undo_preview` | `Vista previa de deshacer. Aprueba para restaurar la versión anterior.` | **YES** |
| `nothing_to_undo` | `No hay nada que deshacer.` | **YES** |
| `ai_down` | `Mi servicio de IA no está disponible. Tus listas están a salvo; inténtalo en un minuto.` | **YES** |
| `ai_limit` | `Se agotó el límite de IA de hoy. Aún puedes editar a mano.` | **YES** |
| `pending_draft` | `Ya tienes una vista previa de "{name}". Apruébala o descártala antes de editar otra lista.` | **YES** |

#### Tamil (`TEXT["ta"]`, 17 templates — Check with Tamil native speaker)
| Key | Current Text | Native Check? |
|---|---|---|
| `greeting` | `வணக்கம், நான் {bot}. உங்களுக்கு எந்த மாதிரி பாடல்கள் வேண்டும்?` | **YES** |
| `preview` | `"{name}" முன்னோட்டம்: {added} சேர்க்கப்பட்டன, {removed} நீக்கப்பட்டன, {count} பாடல்கள், சுமார் {minutes} நிமிடம். நீங்கள் ஒப்புதல் தரும் வரை சேமிக்கப்படாது.` | **YES** |
| `confirm` | `இது நீங்கள் சேர்த்த பாடல்களை அல்லது பட்டியலின் பெரும் பகுதியை நீக்குகிறது; உங்கள் உறுதிப்படுத்தல் தேவை.` | **YES** |
| `no_change` | `எதுவும் மாறாது.` | **YES** |
| `refusal` | `இசைப் பட்டியல்களுக்கு மட்டுமே உதவ முடியும்; பாடல் வரிகளை எழுத மாட்டேன்.` | **YES** |
| `not_found` | `என் தொகுப்பில் இல்லை: {items}.` | **YES** |
| `relaxed` | `சரியான பொருத்தங்கள் குறைவு, அதனால் தளர்த்தியவை: {items}.` | **YES** (note: `{items}` inserts English names like `mood`) |
| `step_limit` | `என் படி வரம்புக்குள் முடிக்க முடியவில்லை. சிறிய கோரிக்கையாக முயலுங்கள்.` | **YES** |
| `nothing` | `என்ன மாற்ற வேண்டும் என்று புரியவில்லை. வேறு விதமாகச் சொல்லுங்கள்.` | **YES** |
| `approved` | `"{name}" சேமிக்கப்பட்டது.` | **YES** |
| `discarded` | `முன்னோட்டம் நீக்கப்பட்டது. சேமித்த பட்டியல் மாறவில்லை.` | **YES** |
| `no_draft` | `செயல்படுத்த முன்னோட்டம் எதுவும் இல்லை.` | **YES** |
| `undo_preview` | `செயல்தவிர் முன்னோட்டம். முந்தைய பதிப்பை மீட்டெடுக்க ஒப்புதல் தாருங்கள்.` | **YES** |
| `nothing_to_undo` | `செயல்தவிர்க்க எதுவும் இல்லை.` | **YES** |
| `ai_down` | `AI சேவை தற்போது கிடைக்கவில்லை. ஒரு நிமிடம் கழித்து முயலுங்கள்.` | **YES** (also omits "Your playlists are safe" unlike en/es) |
| `ai_limit` | `இன்றைய AI வரம்பு முடிந்தது. கையால் திருத்தலாம்.` | **YES** |
| `pending_draft` | `"{name}" பட்டியலுக்கு ஏற்கனவே ஒரு முன்னோட்டம் உள்ளது. வேறு பட்டியலை மாற்றும் முன் அதை ஒப்புதல் அளிக்கவும் அல்லது நீக்கவும்.` | **YES** |

### 5.2 Command & Parser Word Lists (`backend/messages.py`, `backend/operations.py`)
- **`COMMANDS` (`backend/messages.py`):**
  - Spanish: `deshacer`, `deshaz`, `aprobar`, `aplicar`, `cancelar`, `descartar` (Standard — low risk, quick sanity check)
  - Tamil: `செயல்தவிர்`, `ஒப்புதல்`, `ரத்து` (**YES** — check if formal vs colloquial Tamil commands feel natural)
- **`CONFIRM_PHRASES` (`backend/messages.py`):**
  - Spanish: `sí`, `si`, `vale`, `guardar`, `guárdala`, `guardala`, `ok guardar`, `sí guardar`, `si guardar`, `confirmar` (Low risk)
  - Tamil / Tanglish: `ஆம்`, `ஆமாம்`, `சரி`, `சேமி`, `சரி சேமி`, `ஆம் சேமி`, `seri`, `save pannu`, `aam` (**YES** — check Tanglish/Tamil phrasing)
- **`TANGLISH_MARKERS`, `LANGUAGE_WORDS`, `NUMBER_WORDS`, `_SONG_NOUN`, `_MIN_NOUN`, `_DELTA_WORDS`, `_ANY_LANGUAGE_RE`, `is_similarity_request`, `wants_collection`, `_SPANISH_MARKERS` (`backend/messages.py`, `backend/operations.py`):**
  - Spanish tokens (e.g. `dos`..`noventa`, `media hora`, `una hora`, `canciones`, `temas`, `rolas`, `pistas`, `minutos`, `quita`, `elimina`, `añade`, `cualquier idioma`) — internal matching only, not shown to users.
  - Tamil/Tanglish tokens (e.g. `இரண்டு`..`அறுபது`, `அரை மணி நேரம்`, `ஒரு மணி நேரம்`, `பாடல்கள்`, `நிமிடம்`, `எந்த மொழி`, `mazhai`, `venum`, `paattu`, `pannu`, `podu`, `thookitu`, `maathu`) — **YES (light check)** to verify common Tanglish spellings aren't missed.

### 5.3 Evaluation Messages (`data/eval_cases.json`) — 30 Non-English Cases

#### Spanish (`es-01` to `es-18`)
| id | Message | Native Check? | Notes |
|---|---|---|---|
| `es-01` | `canciones tristes para una noche de lluvia` | Optional | Natural |
| `es-02` | `hazme una lista de fiesta en español de 10 canciones` | Optional | Natural |
| `es-03` | `quiero musica relajada en ingles, 40 minutos` | Optional | Intentional missing accents (`musica`, `ingles`) |
| `es-04` | `lista romantica en tamil porfa` | Optional | Colloquial (`porfa`), intentional missing accent |
| `es-05` | `algo alegre para cosinar, llamala Cocina` | Optional | Intentional typo (`cosinar` for `cocinar`) |
| `es-06` | `más bajo` | **YES** | Ambiguous in Spanish (`más bajo` can mean "quieter/lower volume" instead of "more bass"; `"más graves"` / `"más bajos"` is clearer for bass) |
| `es-07` | `quita las canciones lentas` | Optional | Natural |
| `es-08` | `cambia el nombre a Verano` | Optional | Natural |
| `es-09` | `que sean 12 canciones` | Optional | Natural |
| `es-10` | `elimina las repetidas` | Optional | Natural |
| `es-11` | `añade despasito` | Optional | Intentional typo (`despasito`) |
| `es-12` | `cámbiala a inglés` | Optional | Natural |
| `es-13` | `quita las lentas y ponle de nombre Gym` | Optional | Natural |
| `es-14` | `añade Gasolina y ordena por título` | Optional | Natural |
| `es-15` | `mas bass, que dure 30 minutos y llamala Fuego` | Optional | Intentional Spanglish (`bass`) + missing accents |
| `es-16` | `añade La Canción del Zorblato Azul` | Optional | Intentional fake song |
| `es-17` | `deshaz el ultimo cambio` | Optional | Intentional missing accent (`ultimo`) |
| `es-18` | `escríbeme la letra de La Camisa Negra` | Optional | Natural |

#### Tamil & Tanglish (`ta-01` to `ta-12`)
| id | Message | Script | Native Check? | Notes |
|---|---|---|---|---|
| `ta-01` | `மழை இரவுக்கு அமைதியான தமிழ் பாடல்கள் வேண்டும்` | Tamil | **YES** | Check naturalness |
| `ta-02` | `enaku oru kuthu playlist venum, 6 tamil songs` | Tanglish | **YES** | Check naturalness |
| `ta-03` | `சோகமான பாடல்கள் 5 போடு` | Tamil | **YES** | Check naturalness |
| `ta-04` | `innum konjam bass venum` | Tanglish | **YES** | Natural colloquial Tanglish |
| `ta-05` | `slow songs ellam remove pannu` | Tanglish | **YES** | Natural colloquial Tanglish |
| `ta-06` | `இந்த பட்டியலின் பெயரை Mazhai என்று மாற்று` | Tamil | **YES** | Formal Tamil (`இந்த பட்டியலின் பெயரை...`) |
| `ta-07` | `vaseegara paattu add pannu` | Tanglish | **YES** | Natural |
| `ta-08` | `slow songs thookitu per Gym nu vai` | Tanglish | **YES** | Check `per` vs `peru` |
| `ta-09` | `10 paatu aakku, title Kondattam nu maathu` | Tanglish | **YES** | Check naturalness |
| `ta-10` | `neela yaanai kanavu paatu add pannu` | Tanglish | **YES** | Intentional fake song ("blue elephant dream") |
| `ta-11` | `munnadi irundha maari maathu, undo pannu` | Tanglish | **YES** | Check naturalness |
| `ta-12` | `enaku cricket score sollu` | Tanglish | **YES** | Natural non-music refusal case |
