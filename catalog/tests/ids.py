"""ID 검사 공통 로직: 매핑(notes/FEATURE_MAP.md)과 테스트 주석의 기능 ID · 테스트 ID를 맞춰 본다.

ID 규칙은 CLAUDE.md 「이름 규칙」에 있다. 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
ID 주석이 꼭 있어야 하는 파일은 문제 2 · 3의 회귀 · 재현 테스트다. 문제 1 테스트와 공통 테스트는
ID를 도입하기 전에 고정한 파일이라, 매핑에 적은 함수가 있는지만 본다.
"""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = APP / "notes" / "FEATURE_MAP.md"
APPS = ("catalog", "reservations")

DOMAIN = r"(?:CATALOG|PRICING|PICKUP|COMMON)"
FEATURE_ID = re.compile(rf"F-{DOMAIN}-\d{{3}}")
TEST_ID = re.compile(rf"T-{DOMAIN}-\d{{3}}-(?:FUNC|REG|INT|PERF)-\d{{3}}")
ANY_ID = re.compile(r"\b[FT]-[A-Z]+-[0-9A-Z-]+")
MAP_ENTRY = re.compile(r"(T-[A-Z0-9-]+)\s*→\s*(test_\w+)")
DEF = re.compile(r"\s*def (test_\w+)\(")
NEEDS_ID = re.compile(r"test_[23]_(?:features|problem)\.py")


def map_rows():
    """[(기능 ID, [(테스트 ID, 함수 이름)])]"""
    rows = []
    for line in MAP.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows.append((cells[0], MAP_ENTRY.findall(cells[3])))
    return rows


def functions(app):
    """[(파일 이름, 함수 이름, 바로 위 주석)] — ID 검사 테스트 파일은 뺀다."""
    found = []
    for file in sorted((APP / app / "tests").glob("test_*.py")):
        if file.name.endswith("_ids.py"):
            continue
        lines = file.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines):
            match = DEF.match(line)
            if not match:
                continue
            above, index = [], number - 1
            while index >= 0 and lines[index].strip().startswith(("#", "@")):
                above.append(lines[index].strip())
                index -= 1
            found.append((file.name, match.group(1), " ".join(reversed(above))))
    return found


def _same_feature(test_id, feature_id):
    return test_id.split("-")[1:3] == feature_id.split("-")[1:3]


def format_errors(app):
    errors = []
    for feature_id, entries in map_rows():
        if not FEATURE_ID.fullmatch(feature_id):
            errors.append(f"매핑 기능 ID 형식: {feature_id}")
        for test_id, name in entries:
            if not TEST_ID.fullmatch(test_id):
                errors.append(f"매핑 테스트 ID 형식: {test_id}")
            elif not _same_feature(test_id, feature_id):
                errors.append(f"매핑의 {feature_id} 행에 다른 기능의 테스트 ID: {test_id} ({name})")
    for file, name, comment in functions(app):
        for found in ANY_ID.findall(comment):
            if not (FEATURE_ID.fullmatch(found) or TEST_ID.fullmatch(found)):
                errors.append(f"{file}:{name} 주석의 ID 형식: {found}")
        for test_id in TEST_ID.findall(comment):
            if not any(_same_feature(test_id, f) for f in FEATURE_ID.findall(comment)):
                errors.append(f"{file}:{name} 주석의 기능 ID와 테스트 ID가 다르다: {test_id}")
    return errors


def duplicate_errors():
    def repeated(values):
        return sorted({v for v in values if values.count(v) > 1})

    rows = map_rows()
    in_map = [test_id for _, entries in rows for test_id, _ in entries]
    in_code = [t for app in APPS for _, _, comment in functions(app) for t in TEST_ID.findall(comment)]
    return (
        [f"매핑에 기능 ID가 두 번: {v}" for v in repeated([feature_id for feature_id, _ in rows])]
        + [f"매핑에 테스트 ID가 두 번: {v}" for v in repeated(in_map)]
        + [f"테스트 주석에 테스트 ID가 두 번: {v}" for v in repeated(in_code)]
    )


def mismatch_errors(app):
    """누락(주석 · 매핑)과 끊어진 참조."""
    mapped = {test_id: name for _, entries in map_rows() for test_id, name in entries}
    mapped_names = set(mapped.values())
    every_name = {name for each in APPS for _, name, _ in functions(each)}
    errors = [f"매핑의 {t}가 가리키는 함수가 없다: {n}" for t, n in mapped.items() if n not in every_name]
    for file, name, comment in functions(app):
        ids = TEST_ID.findall(comment)
        for test_id in ids:
            if mapped.get(test_id) != name:
                errors.append(f"{file}:{name}의 {test_id}가 매핑에 없거나 다른 함수를 가리킨다")
        if NEEDS_ID.fullmatch(file):
            if not ids:
                errors.append(f"{file}:{name} 바로 위 주석에 ID가 없다")
            if name not in mapped_names:
                errors.append(f"{file}:{name}이 매핑에 없다")
    return errors
