"""Bounded, explainable framing profiles and substantive revision evidence.

These context rules describe an emphasis in a headline/lead. They do not infer
editorial intent, entailment, the truth of a claim, or neutrality of an outlet.
"""
from difflib import SequenceMatcher
from decimal import Decimal, localcontext
import re
import unicodedata
from .newspeak import clarification_delta, framing_cues

VERSION = "meaning-evidence-1.1"
WORD = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+", re.UNICODE)
STOP = set("и в во на по за от к с со из для при у о об а но или это как что который также после перед через будет будут еще уже сегодня вчера новый новые этого сообщили заявил назвал самыми самые странами страны мире мира новость новости".split())
ALIASES = {
    **dict.fromkeys("рф россия россии россию россией российская".split(), "россия"),
    **dict.fromkeys("фрг германия германии германию германией".split(), "германия"),
    **dict.fromkeys("ес евросоюз евросоюза евросоюзе".split(), "евросоюз"),
    **dict.fromkeys("сша америка америки америке".split(), "сша"),
    **dict.fromkeys("украина украины украине украину украиной".split(), "украина"),
    **dict.fromkeys("великобритания великобритании британия британии".split(), "британия"),
    **dict.fromkeys("москва москвы москве москву москвой".split(), "москва"),
    **dict.fromkeys("киев киева киеве киеву киевом".split(), "киев"),
    **dict.fromkeys("харьков харькова харькове харькову харьковом".split(), "харьков"),
}
NUMBERS = {word: str(value) for value, words in enumerate((
    "ноль нуль", "один одна одно", "два две двух", "три трех", "четыре четырех", "пять пяти", "шесть шести",
    "семь семи", "восемь восьми", "девять девяти", "десять десяти", "одиннадцать", "двенадцать",
    "тринадцать", "четырнадцать", "пятнадцать", "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать", "двадцать")) for word in words.split()}
SPEECH = set("сказал сказала сказали заявил заявила заявили сообщил сообщила сообщили".split())
MONTHS = {name: i for i, name in enumerate("января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(), 1)}
REVISION_WORD = re.compile(
    r"(?P<iso>\b\d{4}-\d{2}-\d{2}\b)|(?P<date>\b\d{1,2}\.\d{1,2}\.\d{4}\b)|"
    r"(?P<named_date>\b\d{1,2}\s+(?:" + "|".join(MONTHS) + r")\s+\d{4}\b)|"
    r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?|[^\W\d_]+", re.I)
SCALES = {word: value for value, words in ((3, "тыс тысяча тысячи тысяч"), (6, "млн миллион миллиона миллионов"), (9, "млрд миллиард миллиарда миллиардов")) for word in words.split()}
PROTECTED = set("не нет нельзя никогда никто все вся весь только полностью частично часть большинство меньшинство до после сегодня вчера завтра возможно вероятно может могут якобы обвиняемый подозреваемый осужденный оправданный".split())
ACTION_STATES = (
    ("started", r"\b(?:нача\w*|приступ\w*)\b"),
    ("completed", r"\b(?:заверш\w*|закончи\w*|оконч\w*)\b"),
    ("stopped", r"\b(?:приостанов\w*|останов\w*|отмен\w*|прекрат\w*)\b"),
    ("resumed", r"\b(?:возобнов\w*|восстанов\w*)\b"),
    ("closed", r"\b(?:закры\w*|закро\w*|перекры\w*|перекро\w*)\b"),
    ("opened", r"\b(?:откры\w*|откро\w*)\b"),
    ("permitted", r"\b(?:разреш\w*|одобр\w*|соглас\w*)\b"),
    ("prohibited", r"\b(?:запрет\w*|отказ\w*|отклон\w*)\b"),
)


def _action_states(text):
    return {key for key, pattern in ACTION_STATES if re.search(pattern, text, re.I)}


def _proper_token(item, text):
    raw = item["raw"]
    if not raw[0].isupper(): return False
    if raw.isupper() and len(raw) > 1 or item["key"] in ALIASES.values(): return True
    if word_key(raw) in {"москв", "киев", "вашингтон", "париж", "брюссел", "берлин", "трамп", "путин", "зеленск", "макрон", "мерц"}: return True
    prefix = text[:item["start"]].rstrip(' \t\n«»"“”')
    return bool(prefix) and prefix[-1] not in '.!?:'
EVENT_ALIASES = ((r"^налог", "налоги"), (r"^тариф", "тарифы"),
                 (r"^(?:поддерж|одобр)", "поддержка"), (r"^(?:санкци|ограничительн)", "санкции"),
                 (r"^(?:удар|обстрел|атак)", "атака"), (r"^(?:переговор|обсуждени)", "переговоры"))


def word_key(value):
    value = unicodedata.normalize("NFKC", value).casefold().replace("ё", "е")
    if value in ALIASES:
        return ALIASES[value]
    for pattern, key in EVENT_ALIASES:
        if re.search(pattern, value):
            return key
    root = re.sub(r"(?:иями|ами|ого|ему|ому|ыми|ими|иях|ах|ях|ов|ев|ом|ем|ый|ий|ой|ая|яя|ое|ее|ую|юю|ые|ие|ы|и|а|я|у|ю|е|о)$", "", value)
    return root if len(root) >= 4 else value


def event_words(text):
    return {word_key(m.group()) for m in WORD.finditer(text[:800])
            if len(m.group()) > 2 and m.group().casefold().replace("ё", "е") not in STOP}


# IDs represent a communicative focus, not a manipulation technique.
FRAMES = (
    ("human_impact", "Последствия для людей", 100, r"\b(?:погиб\w*|ранен\w*|жертв\w*|пострада\w*|эвакуир\w*|без\s+(?:света|воды|тепла|электричества)|лишил\w*\s+жилья)\b", "Подчёркнуты последствия события для людей."),
    ("economic_direct", "Прямое описание экономических последствий", 91, r"\b(?:повышен\w*\s+(?:налог\w*|тариф\w*)|налог\w*\s+(?:выраст\w*|повыс\w*)|дефицит\w*\s+(?:товар\w*|продукт\w*)|сокращен\w*\s+(?:постав\w*|рабоч\w*\s+мест\w*))\b", "Последствия описаны прямо: изменение нагрузки, наличие товаров, поставки или рабочие места."),
    ("economic_impact", "Экономические последствия", 90, r"\b(?:подорож\w*|убыт\w*|потер\w*\s+доход\w*|удар\w*\s+по\s+(?:экономик\w*|бюджет\w*|кошельк\w*)|сокращени\w*\s+выплат\w*|рост\w*\s+цен\w*)\b", "В центре внимания — экономические последствия решения или события."),
    ("responsibility", "Ответственность и обвинение", 85, r"\b(?:обвини\w*|винов\w*|ответственност\w*|нес[её]т\s+ответ\w*|возложил\w*\s+вину)\b", "Акцент сделан на том, кому приписывают ответственность. Проверьте, кто высказывает обвинение."),
    ("justification", "Обоснование решения", 80, r"\b(?:из-за|вследствие|ответом\s+на|в\s+ответ\s+на|для\s+защиты|в\s+целях|обоснова\w*|необходим\w*\s+для|оправда\w*\s+(?:решени\w*|мер\w*))\b", "Подчёркнуты причина, цель или обоснование решения; это не подтверждает их истинность."),
    ("legitimacy", "Законность и легитимность", 78, r"\b(?:незакон\w*|правомер\w*|легитим\w*|нелегитим\w*|диктатор\w*|без\s+мандата|нарушени\w*\s+(?:закона|прав))\b", "Оценка события строится через законность, права или легитимность."),
    ("practical", "Практическое влияние", 75, r"\b(?:огранич\w*\s+движени\w*|закро\w*\s+(?:две|три|\d+|часть|полос\w*)|перенес\w*\s+останов\w*|как\s+объехать|сохран\w*\s+проезд\w*|пассажир\w*|отмен\w*\s+рейс\w*)\b", "Выделены изменения, важные для повседневных действий читателя."),
    ("risk", "Риски и прогноз", 70, r"\b(?:грозит|угроз\w*|катастроф\w*|неизбежн\w*|надвигающ\w*|на\s+грани|опасени\w*|риск\w*)\b", "Внимание направлено на возможную опасность или прогноз последствий."),
    ("negative_evaluation", "Критическая оценка", 68, r"\b(?:провал\w*|бездарн\w*|кровав\w*|преступн\w*|предател\w*|скандал\w*|обвал\w*|разрушил\w*)\b", "Используется критическая оценка события или участника. Её авторство и обоснование требуют проверки."),
    ("positive_evaluation", "Успех и положительная оценка", 68, r"\b(?:успеш\w*|побед\w*|прорыв\w*|триумф\w*|историческ\w*\s+успех\w*|достиг\w*\s+согласи\w*)\b", "Подчёркнуты успех, достижение или положительная оценка."),
    ("occupation", "Обозначение территориального контроля", 67, r"\b(?:оккупир\w*|аннексир\w*|захвачен\w*)\b", "Территориальный контроль описан через оккупацию, аннексию или захват. Проверьте правовой и фактический контекст."),
    ("liberation", "Обозначение территориального контроля", 67, r"\b(?:освобожд\w*|освободи\w*)\b", "Территориальный контроль описан через освобождение. Проверьте правовой и фактический контекст."),
    ("uncertainty", "Предположение и оговорки", 60, r"\b(?:возможно|вероятно|предполож\w*|может|могут|могли|планиру\w*|намерен\w*|якобы|по\s+предварительным\s+данным)\b", "Утверждение сопровождается оговоркой или представлено как предположение."),
    ("denial", "Отрицание утверждения", 59, r"\b(?:опроверг\w*|отрица\w*|не\s+подтверд\w*|не\s+будет|не\s+произош\w*)\b", "Подчёркнуто отрицание или отсутствие подтверждения утверждения."),
    ("support", "Поддержка решения", 65, r"\b(?:поддерж\w*|одобри\w*|выступил\w*\s+за)\b", "В центре внимания — поддержка решения участником события."),
    ("opposition", "Критика или отказ", 65, r"\b(?:раскритик\w*|осудил\w*|отверг\w*|отказал\w*|выступил\w*\s+против)\b", "В центре внимания — несогласие, критика или отказ участника события."),
    ("position", "Решение или позиция участника", 35, r"\b(?:поддерж\w*|одобри\w*|призва\w*|отказа\w*|согласил\w*|выступил\w*\s+за|ввел\w*|вв[её]л\w*|объявил\w*)\b", "Сообщается о решении, поддержке или позиции участника события."),
)
COMPILED_FRAMES = [(key, label, priority, re.compile(pattern, re.I), explanation) for key, label, priority, pattern, explanation in FRAMES]


def _clause(text, start, end):
    """A bounded original clause, not an invented summary or isolated changed word."""
    left = max(text.rfind(delimiter, 0, start) for delimiter in (". ", "! ", "? ", "\n", ";", ":"))
    left = 0 if left < 0 else left + (2 if text[left:left + 2] in (". ", "! ", "? ") else 1)
    if start - left > 80:
        left = text.find(" ", start - 80, start) + 1
    stops = [p for delimiter in (". ", "! ", "? ", "\n", ";") if (p := text.find(delimiter, end)) >= 0]
    right = min(stops, default=len(text))
    right = min(right, max(end, start + 150))
    if right < len(text) and text[right:right + 1].isalnum():
        boundary = text.rfind(" ", end, right)
        if boundary > end:
            right = boundary
    while left < start and text[left].isspace(): left += 1
    while right > end and text[right - 1].isspace(): right -= 1
    return left, right


def framing_profile(title, text=""):
    accents = []
    for field, content in (("title", title[:300]), ("text", text[:2500])):
        for key, label, priority, pattern, explanation in COMPILED_FRAMES:
            match = pattern.search(content)
            if not match:
                continue
            if key == "support" and re.search(r"\bне\s+(?:(?:стал[аи]?|будет)\s+)?$", content[max(0,match.start()-22):match.start()], re.I):
                key, label, explanation = "opposition", "Критика или отказ", "В тексте отрицается поддержка решения; проверьте автора и контекст высказывания."
            start, end = _clause(content, *match.span())
            if key in {"liberation", "occupation"} and not re.search(r"\b(?:территори|город|район|село|посел|деревн|област|регион|земл|побереж|остров|крым|донецк|луганск|херсон|запорож|судет|харьков|изюм|мариупол|бахмут|авдеев|купянск)[а-яё]*\b", content[start:end], re.I):
                continue
            accents.append({"id": key, "label": label, "explanation": explanation,
                            "priority": priority + (200 if field == "title" else 0) + (65 if match.start() < len(content) / 3 else 0),
                            "evidence": {"field": field, "start": start, "end": end, "quote": content[start:end]}})
    for accent in framing_cues(title,text):
        field=accent['evidence']['field'];content=title[:300] if field=='title' else text[:2500]
        accent['priority']+=(200 if field=='title' else 0)+(65 if accent['evidence']['start']<len(content)/3 else 0)
        accents.append(accent)
    accents.sort(key=lambda item: item["priority"], reverse=True)
    unique = []
    for accent in accents:
        if (accent["id"],accent["evidence"]["field"]) not in {(item["id"],item["evidence"]["field"]) for item in unique}:
            unique.append(accent)
    accents = unique[:8]
    primary = accents[0] if accents else None
    return {"method": VERSION, "basis": "headline_and_lead", "accents": accents,
            "signature": tuple(sorted(item["id"] for item in accents)),
            "focus": primary["label"] if primary else "Сообщение о событии",
            "explanation": primary["explanation"] if primary else "Специальный акцент текущих контекстных правил не найден. Это не оценка нейтральности текста."}


def evidence_parts(text, evidence, field):
    ranges = [item for item in evidence if item["field"] == field and 0 <= item["start"] < item["end"] <= len(text)
              and text[item["start"]:item["end"]] == item["quote"]]
    edges = sorted({0, len(text), *(point for item in ranges for point in (item["start"], item["end"]))})
    result = []
    for start, end in zip(edges, edges[1:]):
        matches = [item for item in ranges if item["start"] < end and start < item["end"]]
        part = {"text": text[start:end], "changed": bool(matches)}
        if matches:
            part["explanation"] = " ".join(dict.fromkeys(item.get("explanation", "Смысловой акцент. Проверьте контекст публикации.") for item in matches))
        result.append(part)
    return result


def profile_evidence(profile):
    return [{**item["evidence"], "explanation": item["label"] + ": " + item["explanation"]} for item in profile["accents"]]


def _revision_tokens(text):
    tokens = []
    for match in REVISION_WORD.finditer(text):
        raw = match.group(); value = unicodedata.normalize("NFKC", raw).casefold().replace("ё", "е")
        if match.lastgroup == "iso": value = "дата:" + value
        elif match.lastgroup == "date":
            day, month, year = value.split("."); value = f"дата:{year}-{int(month):02d}-{int(day):02d}"
        elif match.lastgroup == "named_date":
            day, month, year = value.split(); value = f"дата:{year}-{MONTHS[month]:02d}-{int(day):02d}"
        else:
            value = ALIASES.get(value, NUMBERS.get(value, value))
            if value in SPEECH: value = "сообщение_источника"
            if value[0].isdigit():
                number = re.sub(r"\s", "", value).replace(",", ".")
                integer, point, fraction = number.partition(".")
                number = (integer.lstrip("0") or "0") + ("." + fraction.rstrip("0") if point and fraction.rstrip("0") else "")
                value = "число:" + number
        tokens.append({"key": value, "start": match.start(), "end": match.end(), "raw": raw})
    result = []; index = 0
    while index < len(tokens):
        item = tokens[index]
        if (item["key"].startswith("число:") and index + 1 < len(tokens) and tokens[index + 1]["key"] in SCALES
                and text[item["end"]:tokens[index + 1]["start"]].strip() in ("", ".") and len(item["key"]) < 60):
            scale = tokens[index + 1]
            with localcontext() as context:
                context.prec = 80
                value = format(Decimal(item["key"].split(":", 1)[1]).scaleb(SCALES[scale["key"]]), "f")
            if "." in value: value = value.rstrip("0").rstrip(".")
            item = {"key": "число:" + value, "start": item["start"], "end": scale["end"], "raw": text[item["start"]:scale["end"]]}
            index += 1
        result.append(item); index += 1
    return result


def _one_typo(a, b):
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        different = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        return len(different) == 1 or (len(different) == 2 and different[1] == different[0] + 1 and a[different[0]] == b[different[1]] and a[different[1]] == b[different[0]])
    short, long = (a, b) if len(a) < len(b) else (b, a)
    i = next((i for i, (x, y) in enumerate(zip(short, long)) if x != y), len(short))
    return short[i:] == long[i + 1:]


def substantive_revision(before, after):
    """Return only evidence-bearing content changes; punctuation/typos are excluded."""
    old, new = _revision_tokens(before), _revision_tokens(after)
    a, b = [item["key"] for item in old], [item["key"] for item in new]
    if a == b:
        # A reciprocal change of two participants can reverse agent/patient.
        # One corrected case ending or capitalization is insufficient evidence.
        nominative = re.compile(r"(?:Россия|Украина|Германия|Франция|Британия|Москва|Киев|Харьков)", re.I)
        roles = [(left, right) for left, right in zip(old, new)
                 if left["key"] in ALIASES.values()
                 and bool(nominative.fullmatch(left["raw"])) != bool(nominative.fullmatch(right["raw"]))]
        old_subjects=sum(bool(nominative.fullmatch(left["raw"])) for left, _ in roles)
        new_subjects=sum(bool(nominative.fullmatch(right["raw"])) for _, right in roles)
        if (not re.search(r"\b(?:РФ|ФРГ)\b", before + " " + after, re.I)
                and len({left["key"] for left, _ in roles}) >= 2 and old_subjects == new_subjects and old_subjects > 0):
            reason = {"id": "participants", "label": "Изменена роль участника", "explanation": "Взаимно изменились формы названий участников; проверьте, кто совершает действие и на кого оно направлено."}
            return _revision_result(before, after,
                [(left["start"], left["end"]) for left, _ in roles],
                [(right["start"], right["end"]) for _, right in roles], [reason], 1, 0)
        return None
    clarification=clarification_delta(before,after)
    if clarification:
        reason={"id":"clarification","label":"Добавлено содержательное уточнение", "explanation":"После формулировки об уточнении в новой версии появились новые сведения о причине или последствиях. Достоверность и связь сведений требуют проверки."}
        return _revision_result(before,after,[clarification['before_span']],[clarification['after_span']],[reason],1,0)
    prefix = 0
    while prefix < min(len(a), len(b)) and a[prefix] == b[prefix]: prefix += 1
    suffix = 0
    while suffix < min(len(a), len(b)) - prefix and a[-suffix - 1] == b[-suffix - 1]: suffix += 1
    a_end, b_end = len(a) - suffix, len(b) - suffix
    matcher = SequenceMatcher(None, a[prefix:a_end], b[prefix:b_end], autojunk=True)
    old_ranges, new_ranges, reasons = [], [], []
    meaningful, ignored = 0, 0
    for tag, x, y, u, v in matcher.get_opcodes():
        if tag == "equal": continue
        x += prefix; y += prefix; u += prefix; v += prefix
        left, right = old[x:y], new[u:v]
        changed = left + right
        if (len(left) == len(right) == 1 and not any(_proper_token(item, before if item in left else after) or item["key"] in PROTECTED or item["key"].startswith("число:") for item in changed)
                and _action_states(left[0]["raw"]) == _action_states(right[0]["raw"])
                and _one_typo(left[0]["key"], right[0]["key"])):
            ignored += 1; continue
        if changed and all(item["key"] in {"и", "также", "тоже"} for item in changed):
            ignored += 1; continue
        values = {item["key"] for item in changed}
        raw = " ".join(item["raw"] for item in changed)
        if any(value.startswith("дата:") for value in values):
            reason = ("time", "Изменена дата события", "Изменился календарный день, а не способ записи даты.")
        elif any(value.startswith("число:") for value in values):
            reason = ("numbers", "Изменены численные данные", "Изменилось число или количество, а не только его оформление.")
        elif values & {"не", "нет", "нельзя", "никогда", "никто"}:
            reason = ("negation", "Изменено отрицание", "Добавлено, удалено или заменено отрицание утверждения.")
        elif values & {"возможно", "вероятно", "может", "могут", "якобы"} or re.search(r"\b(?:подтверд|опроверг|предполож)\w*", raw, re.I):
            reason = ("certainty", "Изменена степень уверенности", "Утверждение стало определённее либо получило оговорку или опровержение.")
        elif re.search(r"\b(?:сегодня|завтра|вчера|срок|декабр|ноябр|январ|феврал|март|апрел|ма[йяе]|июн|июл|август|сентябр|октябр)\w*", raw, re.I):
            reason = ("time", "Изменён срок или время", "Поменялась временная привязка события, а не пунктуация.")
        elif re.search(r"\b(?:полностью|частично|все|всех|только|часть|большинство|меньшинство)\b", raw, re.I):
            reason = ("scope", "Изменён масштаб утверждения", "Поменялись охват, ограничение или степень действия.")
        elif re.search(r"\b(?:подозреваем|обвиняем|осужден|оправдан|приговор|подтвержден|доказан)\w*", raw, re.I):
            reason = ("status", "Изменён статус или утверждаемый факт", "Поменялся правовой статус либо стадия подтверждения сведений.")
        elif re.search(r"\b(?:источник|эксперт|сообщен|данным|словам|расследование)\w*", raw, re.I):
            reason = ("source", "Уточнён источник утверждения", "Изменилось, на чьи данные или высказывание опирается публикация.")
        elif any(_proper_token(item, before) for item in left) or any(_proper_token(item, after) for item in right):
            reason = ("participants", "Изменён участник или объект", "Изменилось название, имя или обозначение объекта; проверьте, о ком идёт речь.")
        elif _action_states(" ".join(item["raw"] for item in left)) != _action_states(" ".join(item["raw"] for item in right)):
            reason = ("event_status", "Изменён ход или результат события", "Поменялись начало, завершение, отмена, разрешение или другой результат действия.")
        elif values & {"из", "в", "до", "после", "перед", "благодаря", "вследствие"}:
            reason = ("relation", "Изменена связь событий или объектов", "Изменилась формулировка причины, последовательности или направления действия; проверьте связь по контексту.")
        else:
            def local_profile(text, tokens, changed, index):
                at = changed[0]["start"] if changed else tokens[index]["start"] if index < len(tokens) else len(text)
                end = changed[-1]["end"] if changed else at
                return framing_profile(text[max(0, at-100):end+100])["signature"]
            old_frame = local_profile(before, old, left, x)
            new_frame = local_profile(after, new, right, u)
            if old_frame == new_frame:
                # A different vocabulary alone is insufficient evidence of a
                # substantive revision. Ambiguous rewrites are not published.
                ignored += 1; continue
            reason = ("framing", "Изменена оценка или подача", "Замена затрагивает оценку, обоснование, последствия или другой смысловой акцент.")
        meaningful += 1
        if reason[0] not in {item["id"] for item in reasons}: reasons.append(dict(zip(("id", "label", "explanation"), reason)))
        if left: old_ranges.append((left[0]["start"], left[-1]["end"]))
        if right: new_ranges.append((right[0]["start"], right[-1]["end"]))
        # A deletion/insertion still needs aligned context on the empty side.
        if not left: old_ranges.append((old[x]["start"] if x < len(old) else len(before),) * 2)
        if not right: new_ranges.append((new[u]["start"] if u < len(new) else len(after),) * 2)
    return _revision_result(before, after, old_ranges, new_ranges, reasons, meaningful, ignored) if meaningful else None


def _revision_result(before, after, old_ranges, new_ranges, reasons, count, ignored):
    def excerpt(text, ranges):
        first = ranges[0][0] if ranges else 0
        start = max(0, first - 180); end = min(len(text), first + 400)
        if start and text[start - 1:start].isalnum():
            space = text.find(" ", start, first)
            if space >= 0: start = space + 1
        points = sorted({start, end, *(max(start, min(end, point)) for pair in ranges for point in pair)})
        return [{"text": text[a:b], "changed": any(x < b and a < y for x, y in ranges)} for a, b in zip(points, points[1:]) if b > a]
    return {"before": excerpt(before, old_ranges), "after": excerpt(after, new_ranges),
            "significance": {"kind": "content", "method": VERSION, "reasons": reasons,
                             "meaningful_edits": count, "editorial_edits_ignored": ignored}}
