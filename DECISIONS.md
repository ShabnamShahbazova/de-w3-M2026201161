# Qərar jurnalı — Həftə 3

**Şəbnəm Şahbazova** · ID **2026201161** · qrup **656TR1**

Hər qərar: nə seçdim → hansı alternativi rədd etdim → niyə (öz datamla).

---

## 1. Dənəvərlik: **bir sətir = bir bilet satışı**

* **Seçim:** `fact_event` sətrinin dənəvərliyi **satış hadisəsidir**
  (`event_id`). Bilet sayı ayrı sətirlər deyil, `quantity` sütunudur.
* **Rədd edilən alternativ:** hər **bilet** üçün ayrı sətir (25 000 → 62 863 sətir).
* **Niyə:** (1) qiymət və endirim **əməliyyat səviyyəsində** verilir — 3 bilet
  bir kassir əməliyyatında satılıbsa, onların qiyməti birdir; hər biletə sətir
  ayırsaq `unit_price`-u 3 dəfə təkrarlamalı olardıq; (2) "neçə satış
  əməliyyatı oldu" sualı (`COUNT(*) = 25 000`) məhv olardı — 62 863 sətirdən onu
  geri qaytarmaq mümkün deyil; (3) hesabat sorğuları (`SUM(quantity)`) onsuz da
  düzgün işləyir. **Qiyməti:** "hansı bilet hansı oturacaqda" kimi sual
  verilərsə, ayrıca bilet cədvəli lazım olar — bu domen üçün tələb olunmur.

## 2. Surroqat açarlar: **`person_sk`, `item_sk`, `branch_sk`**

* **Seçim:** hər ölçüyə surroqat (süni) açar; natural açar (`person_id`,
  `item_id`, `branch_name`) ölçüdə **saxlanılır**.
* **Rədd edilən alternativ:** faktı natural açarla (`person_id`) bağlamaq.
* **Niyə:** SCD 2 səbəbindən `person_id = 46` **3 fərqli sətrə** uyğun gəlir
  (`person_sk` 48, 49, 50). Natural açarla birləşdirmə hər faktı 3 versiyaya
  "yapışdırar" və gəliri **3 dəfə** sayardı (25 000 × 3 = 75 000 sətir).
  Surroqat açar olmadan tarixi düzgün birləşdirmək mümkün deyil. Natural açarı
  da saxladım ki, mənbə faylla əlaqə və yoxlama itməsin.

## 3. SCD tipi: **tip 2** (tip 1 / tip 3 deyil)

* **Seçim:** `dim_person` — SCD **tip 2**: hər dəyişiklik yeni sətir,
  `valid_from` / `valid_to` / `is_current`.
* **Rədd edilən alternativlər:**
  1. *Tip 1* (köhnə dəyəri üzərinə yaz) — keçmiş itər: "iyunda Səbail filialı
     nə qədər qazandı" sualına cavab vermək **mümkün olmazdı**.
  2. *Tip 3* (əvvəlki dəyər üçün ayrı sütun) — yalnız **bir** keçmişi saxlayır;
     bizdə `person_id = 46` **3 versiyaya** malikdir (Xətai standart → Səbail
     premium → Xətai premium), tip 3 ikinci dəyişiklikdə birinci versiyanı itirərdi.
* **Niyə:** tapşırığın (e) bəndi məhz tarixi düzgünlüyü yoxlayır. Ölçülən fərq:
  SCD 2 ilə Səbail 469 648.66, SCD 1 ilə 466 453.63 — **3 195.03 AZN** fərq;
  plan üzrə isə `standart`-dan `premium`-a **8 414.00 AZN** keçir. Yəni SCD tipi
  seçimi hesabat rəqəmini **birbaşa dəyişir**.

## 4. Qiymət: faktda **satış anındaki** `unit_price` saxlanılır

* **Seçim:** `fact_event.unit_price` sütunu var, `revenue` də orada hesablanır.
* **Rədd edilən alternativ:** gəliri yalnız `dim_item.price`-dan hesablamaq
  (`SUM(quantity * i.price)`).
* **Niyə:** `dim_item` **SCD 1**-dir — film qiyməti dəyişsə, köhnə satışlar da
  yeni qiymətlə hesablanardı və keçmiş gəlir **retroaktiv** dəyişərdi. Satış
  anındaki qiyməti faktda saxlayanda keçmiş sabitlənir; `dim_item.price` isə
  "indi nə qədərdir" sualına cavab verir. Yoxlama: `SUM(revenue) = 1 424 859.45`.

## 5. `dim_date` — **generatorla**, əl ilə siyahı yox

* **Seçim:** `queries/00_dim_date_fill.sql` — `GENERATE_SERIES` üzərindən bir
  `INSERT … SELECT`.
* **Rədd edilən alternativ:** Python-da `pandas.date_range` ilə 332 sətri
  yazmaq.
* **Niyə:** tarix aralığı **fakt cədvəlindən** götürülür (`2026-01-01 …
  2026-11-28`); data dəyişəndə cədvəl avtomatik uyğunlaşır, əl ilə siyahı isə
  köhnəlir. 332 sətir bir SQL əmri ilə yaranır — Python dövrü lazım deyil.

## 6. İndeks: **ölçdüm və qəsdən əlavə etmədim**

* **Seçim:** sxemdə əlavə indeks **yoxdur**; `src/index_demo.py` yalnız
  nümayiş üçün indeks qurub sonra silir.
* **Rədd edilən alternativ:** "hər xarici açara indeks qoy" vərdişi.
* **Niyə:** 25 000 sətirlik cədvəldə `fact_event(item_sk)` indeksi planı
  **dəyişmir** (hər üç ölçmədə Sequential Scan) və vaxta təsir etmir; nəzarət
  ölçməsi (indeks silindi → 10.39 ms, indekslə 10.83 ms) fərqin indeksdən
  olmadığını göstərir. 500 000 sətirdə isə selektiv filtrdə **2.00×** qazanc
  verir (1.487 → 0.742 ms). Yəni indeks **sualtı filterə** görə qoyulur, "hər
  yerdə" yox — buna görə qərarı ölçmə ilə əsaslandırdım.

## 7. Injection testi **surət bazada**

* **Seçim:** `src/injection_demo.py` iki surət fayl yaradır
  (`data/injection_lab_*.duckdb`), testdən sonra silir.
* **Rədd edilən alternativ:** dağıdıcı `DROP TABLE` testini əsas
  `data/warehouse.duckdb` üzərində aparmaq.
* **Niyə:** nümayişin məqsədi **zəifliyi göstərməkdir** — o cümlədən bazanı
  silə bilən zəifliyi. Əsas bazada aparılsaydı, hər nümayişdən sonra 19 saniyəlik
  yükləmə lazım olardı və "test bazanı dağıtdı" riski qalardı. Surətdə isə
  nəticə realdır: təhlükəli versiyada `fact_event` **həqiqətən silinir**,
  təhlükəsiz versiyada cədvəl yerində qalır.
