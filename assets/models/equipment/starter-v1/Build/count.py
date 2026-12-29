from forge import sets

for name, item in sets.items():
    counts = [sum(len(f) - 2 for f in m["faces"]) for m in item["parts"].values()]
    print(name, sum(counts), counts)
