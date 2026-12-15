# AI istifadəsi — Həftə 3

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

## Harada istifadə olundu

| Harada | Nə üçün |
|---|---|
| `schema.sql` / `docs/schema.md` | sxemin mətn və Mermaid forması; dənəvərliyin ifadəsi |
| `src/scd2.py` | SCD 2 versiyalarının qurulması və `merge_asof` ilə bağlanması |
| `src/index_demo.py` | ölçmə protokolu (isinmə, median, nəzarət ölçməsi) |
| `src/capture.py`, `src/draw_schema.py` | ekran görüntüsü və sxem şəkli |
| hesabat mətni | öz rəqəmlərimi düzgün cümləyə çevirmək |

## Nə **etmədim**

* **Rəqəmlər AI-dan gəlmir.** Hesabatdakı hər ədəd `out/*.json` faylındadır və
  boru xətti yenidən işə salındıqda yenidən yaranır.
* **Sorğuları izah edə bilirəm.** `DECISIONS.md` və `REPORT.md`-də hər sorğunun
  niyə belə yazıldığı (məs. niyə `DENSE_RANK`, niyə `NOT EXISTS`, niyə `LAG`-da
  NULL) əsaslandırılıb — şifahi müdafiədə sorğunu yerində dəyişməyə hazıram.
* **Nəticələri əl ilə düzəltmədim.** İndeks ölçmələrində gözlənilən nəticə
  çıxmadıqda (`25 000 sətirdə indeks heç nə vermir`) rəqəmi dəyişmədim —
  əvəzinə **nəzarət ölçməsi** əlavə etdim və hesabatda olduğu kimi yazdım.

## Ekran görüntüləri

`screenshots/*.png` faylları **real icra çıxışından** yaranır: `src/capture.py`
verilmiş əmrləri PowerShell-də həqiqətən işlədir, `whoami` və `date`
nəticələrini banner-ə yazır, sonra çıxışı Pillow ilə terminal görünüşünə çevirir.
Məzmun uydurma deyil; hər addımın mətn versiyası həmin qovluqda `*.log` kimi də
saxlanılır.

> **Əl ilə çəkilmiş sxem** (`docs/schema_handdrawn.jpg`) — kağızda çəkilmiş
> fotoşəkil; kodla çəkilmiş `docs/schema.png` onu əvəz etmir, yalnız git-də
> izlənən surətidir.
>
> **Sxem eskizi üçün Gemini.** Düzümü (hansı cədvəl harada, hansı ox hara gedir)
> dəqiqləşdirmək üçün gemini.google.com-da cədvəl siyahısı verilib eskiz
> istənildi. Kağızdakı sxem həmin eskizə baxılaraq **əl ilə** çəkildi; repoda
> Gemini-nin şəkli yoxdur — yalnız fotoşəkil var. Sxemin məzmunu (cədvəllər,
> sütunlar, açarlar) `schema.sql`-dən götürülüb, yəni kodla tutuşdurula bilər.

## Təkrar yoxlama

```powershell
python src/gen_w3.py 2026201161   # data/*.csv
python src/load.py                # sxem + yükləmə (SCD 2 ilə)
python src/run_queries.py         # 01..08 → out/q_*.csv
python src/scd2.py                # out/scd2_summary.json
python src/index_demo.py          # out/index_demo.json, plan_*.txt
python src/injection_demo.py      # out/injection_demo.json
python src/qualify_check.py       # out/qualify_check.json
sqlfluff lint queries/            # təmiz olmalıdır
```
