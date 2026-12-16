import json

MATMECH_DEPTS = {
    "Кафедра теории упругости им.Н.Ф.Морозова",
    "Кафедра гидроаэромеханики",
    "Кафедра общей математики и информатики",
    "Кафедра системного программирования",
    "Кафедра информатики",
    "Кафедра прикладной кибернетики",
    "Кафедра математического анализа",
    "Кафедра астрофизики",
    "Кафедра теоретической и прикладной механики",
    "Кафедра небесной механики",
    "Кафедра высшей алгебры и теории чисел",
    "Кафедра статистического моделирования",
    "Кафедра высшей геометрии",
    "Кафедра теории вероятностей и математической статистики",
    "Кафедра параллельных алгоритмов",
    "Кафедра математической физики",
    "Кафедра информационно-аналитических систем",
    "Кафедра астрономии",
    "Кафедра физической механики",
    "Кафедра вычислительной математики",
    "Кафедра дифференциальных уравнений",
    "Кафедра теоретической кибернетики",
    "Кафедра исследования операций",
}

def normalize_dept(d):
    d = d.strip()
    if d.startswith("Кафедра теории упругости"):
        return "Кафедра теории упругости им.Н.Ф.Морозова"
    if d.startswith("Кафедра общей математики"):
        return "Кафедра общей математики и информатики"
    return d

with open('publications.json', encoding='utf-8') as f:
    data = json.load(f)

original_count = len(data)
filtered = []
removed_fios = []
for t in data:
    d = normalize_dept(t.get('department', ''))
    if d in MATMECH_DEPTS:
        t['department'] = d
        filtered.append(t)
    else:
        removed_fios.append((t.get('fio', '?'), d))

print(f"Original: {original_count}, Filtered: {len(filtered)}, Removed: {original_count - len(filtered)}")
print("\nRemoved teachers:")
for fio, d in removed_fios:
    print(f"  {fio} — {d}")

with open('publications.json', 'w', encoding='utf-8') as f:
    json.dump(filtered, f, ensure_ascii=False, indent=2)
print("\nSaved filtered publications.json")
