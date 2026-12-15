"""4-cü addım — SCD tip 2 (Slowly Changing Dimension, Type 2).

`changes` faylındakı hər dəyişiklik (`new_branch`, `new_plan`, `changed_at`)
şəxs ölçüsündə **yeni versiya** yaradır:

    köhnə versiya:  valid_to = changed_at - 1 gün,  is_current = FALSE
    yeni versiya:   valid_from = changed_at,       valid_to = NULL, is_current = TRUE

Interval **qapalı** [valid_from, valid_to]-dur və kəsişmir:
`valid_from <= event_date <= valid_to`.
Heç nəyi dəyişməyən (`branch` və `plan` eyni qalan) sətirlər versiya yaratmır.
"""
from __future__ import annotations

import pandas as pd

from config import out


def build_versions(people: pd.DataFrame, changes: pd.DataFrame,
                   data_start: str) -> pd.DataFrame:
    ch = changes.copy()
    ch["changed_at"] = pd.to_datetime(ch["changed_at"]).dt.date
    ch = ch.sort_values(["person_id", "changed_at"])

    by_person: dict[int, list] = {}
    for c in ch.itertuples():
        by_person.setdefault(int(c.person_id), []).append(c)

    start = pd.to_datetime(data_start).date()
    rows: list[dict] = []
    sk = 0

    for p in people.sort_values("person_id").itertuples():
        pid = int(p.person_id)
        cur_branch, cur_plan = p.branch, p.plan
        vfrom = start
        for c in by_person.get(pid, []):
            new_branch = c.new_branch if isinstance(c.new_branch, str) and c.new_branch else cur_branch
            new_plan = c.new_plan if isinstance(c.new_plan, str) and c.new_plan else cur_plan
            if (new_branch, new_plan) == (cur_branch, cur_plan):
                continue                                   # mənasız dəyişiklik
            changed = c.changed_at
            if changed <= vfrom:
                cur_branch, cur_plan = new_branch, new_plan
                continue
            sk += 1
            rows.append({"person_sk": sk, "person_id": pid, "name": p.name,
                         "branch": cur_branch, "plan": cur_plan,
                         "valid_from": vfrom,
                         "valid_to": changed - pd.Timedelta(days=1),
                         "is_current": False})
            vfrom, cur_branch, cur_plan = changed, new_branch, new_plan

        sk += 1
        rows.append({"person_sk": sk, "person_id": pid, "name": p.name,
                     "branch": cur_branch, "plan": cur_plan,
                     "valid_from": vfrom, "valid_to": None, "is_current": True})

    return pd.DataFrame(rows)


def resolve_person_sk(events: pd.DataFrame, versions: pd.DataFrame) -> pd.DataFrame:
    """Hər event-i öz tarixinə uyğun şəxs versiyasına (person_sk) bağlayır."""
    ev = events.copy()
    ev["event_date"] = pd.to_datetime(ev["event_date"]).astype("datetime64[ns]")
    ver = versions[["person_id", "valid_from", "person_sk"]].copy()
    ver["valid_from"] = pd.to_datetime(ver["valid_from"]).astype("datetime64[ns]")
    ver = ver.sort_values("valid_from").reset_index(drop=True)
    ev = ev.sort_values("event_date").reset_index(drop=True)

    merged = pd.merge_asof(
        ev, ver,
        left_on="event_date", right_on="valid_from",
        by="person_id", direction="backward",
    )
    if merged["person_sk"].isna().any():
        raise ValueError("bəzi event-lər heç bir versiyaya düşmədi")
    merged["event_date"] = merged["event_date"].dt.date
    return merged.drop(columns=["valid_from"])


def summary(versions: pd.DataFrame) -> dict:
    multi = versions.groupby("person_id").size()
    most = int(multi.idxmax())
    info = {
        "rows": int(len(versions)),
        "persons": int(versions["person_id"].nunique()),
        "persons_with_changes": int((multi > 1).sum()),
        "max_versions_for_one_person": int(multi.max()),
        "most_changed_person_id": most,
        "most_changed_versions": int(multi.max()),
    }
    with open(out("scd2_summary.json"), "w", encoding="utf-8") as f:
        import json
        json.dump(info, f, ensure_ascii=False, indent=2)
    return info


if __name__ == "__main__":
    from config import raw

    people = pd.read_csv(raw("people"))
    changes = pd.read_csv(raw("changes"))
    events = pd.read_csv(raw("events"))
    v = build_versions(people, changes, events["event_date"].min())
    print(summary(v))
    print(v[v["person_id"] == summary(v)["most_changed_person_id"]].to_string(index=False))
