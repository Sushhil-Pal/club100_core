def merge(related, personalized, owned, available):
    """Related rows first in configured order, then ranked personalized rows."""
    result = {}
    for source, rows in (("related", related), ("personalized", personalized)):
        for row in rows:
            target = row["programId"]
            if target in owned or target not in available:
                continue
            item = result.setdefault(target, {"programId": target, "sources": [], "reasons": []})
            if source not in item["sources"]:
                item["sources"].append(source)
            for reason in row["reasons"]:
                if reason and reason not in item["reasons"]:
                    item["reasons"].append(reason)
    return list(result.values())
