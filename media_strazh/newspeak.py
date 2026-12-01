"""Original context rules informed by published examples, not a copied dictionary.

No publisher identity, political stance or presumed real-world event supplies a
finding. Literal meanings and an explicit explanation can suppress a cue.
"""
import re


def rx(pattern):
    return re.compile(pattern, re.I)


# Short common-language expressions are candidates; explanatory text is our own.
ECONOMY = (r"\b(?:налогов[а-яё]*\s+донастройк[а-яё]*|донастройк[а-яё]*\s+(?:налог[а-яё]*|налогов[а-яё]*\s+систем[а-яё]*)|"
           r"(?:бюджетн[а-яё]*|инвестиционн[а-яё]*)\s+сдержанност[а-яё]*|управляем[а-яё]*\s+сжати[а-яё]*|"
           r"корректировк[а-яё]*\s+ассортимент[а-яё]*|компактн[а-яё]*\s+урожа[а-яё]*)\b")
DIGITAL = r"\b(?:мер[а-яё]*\s+технологическ[а-яё]*\s+воздействи[а-яё]*|период[а-яё]*\s+охлаждени[а-яё]*)\b"
VAGUE_CAUSE = r"\b(?:неблагоприятн[а-яё]*\s+внешн[а-яё]*\s+фактор[а-яё]*|внешн[а-яё]*\s+вмешательств[а-яё]*|(?:других\s+)?известн[а-яё]*\s+событи[а-яё]*)\b"
PROMISE = rx(r"\b(?:обстоятельства\s+(?:(?:произошедшего|происшествия|аварии|инцидента)\s+)?уточняются|"
             r"(?:причины|данные|сведения|информация)\s+(?:(?:о\s+пострадавших|произошедшего|инцидента)\s+)?уточняются|"
             r"(?:информация|материал|публикация|новость)\s+буд(?:ет|ут)\s+(?:дополнен[а-яё]*|уточнен[а-яё]*|обновлен[а-яё]*|уточн[её]н[а-яё]*))\b")
PUBLIC_ECONOMY = rx(r"\b(?:налог[а-яё]*|бюджет[а-яё]*|индексаци[а-яё]*|выплат[а-яё]*|пенси[а-яё]*|инвестиц[а-яё]*|"
                    r"отрасл[а-яё]*|экономик[а-яё]*|производств[а-яё]*|угольн[а-яё]*|промышленн[а-яё]*|"
                    r"магазин[а-яё]*|товар[а-яё]*|постав[а-яё]*|продукт[а-яё]*|ритейл[а-яё]*|зерн[а-яё]*|пшениц[а-яё]*)\b")
DIGITAL_CONTEXT = rx(r"\b(?:интернет[а-яё-]*|сайт[а-яё]*|ресурс[а-яё]*|сервис[а-яё]*|мессенджер[а-яё]*|"
                     r"СМС|SMS|сим[- ]карт[а-яё]*|мобильн[а-яё]*\s+связ[а-яё]*|роуминг[а-яё]*|Роскомнадзор[а-яё]*|РКН)\b")
LITERAL_COOLING = rx(r"\b(?:страхов[а-яё]*|кредит[а-яё]*|покупк[а-яё]*|договор[а-яё]*|теплообмен[а-яё]*|"
                    r"радиатор[а-яё]*|процессор[а-яё]*|двигател[а-яё]*|хладагент[а-яё]*)\b")
EVENT_OBJECT = rx(r"\b(?:НПЗ|поезд[а-яё]*|железнодорожн[а-яё]*|электровоз[а-яё]*|вагон[а-яё]*|"
                  r"завод[а-яё]*|предприяти[а-яё]*|подстанци[а-яё]*|энерго[а-яё]*|связ(?:ь|и|ью)|интернет[а-яё]*|"
                  r"транспорт[а-яё]*|аэропорт[а-яё]*|рейс[а-яё]*|электричеств[а-яё]*|снабжени[а-яё]*)\b")
DISRUPTION = rx(r"\b(?:поврежд[а-яё]*|разруш[а-яё]*|ремонт[а-яё]*|останов[а-яё]*|приостанов[а-яё]*|"
                r"отключ[а-яё]*|перебо[а-яё]*|сбо[йяею][а-яё]*|пострада[а-яё]*|не\s+работ[а-яё]*|ограниченн[а-яё]*\s+режим[а-яё]*)\b")
CONCRETE_CAUSE = rx(r"\b(?:атак[а-яё]*|БПЛА|беспилотник[а-яё]*|обстрел[а-яё]*|взрыв[а-яё]*|"
                    r"коротк[а-яё]*\s+замыкани[а-яё]*|поджог[а-яё]*|диверси[а-яё]*|кибератак[а-яё]*|"
                    r"сход[а-яё]*\s+с\s+рельс[а-яё]*|шторм[а-яё]*|ураган[а-яё]*|ливн[а-яё]*|"
                    r"сильн[а-яё]*\s+ветр[а-яё]*|повреждени[а-яё]*\s+кабел[а-яё]*)\b")
EXPLICIT_CAUSE = rx(r"\b(?:из-за|вследствие|после|причин[а-яё]*|в\s+результате|вызван[а-яё]*|"
                   r"вызвал[а-яё]*|речь\s+ид[её]т|име[а-яё]*\s+в\s+виду)\b")
TRAINING = rx(r"\b(?:тренаж[её]р[а-яё]*|симулятор[а-яё]*|учебн[а-яё]*\s+(?:упражнени[а-яё]*|задач[а-яё]*))\b")
MATH_LESSON = rx(r"\b(?:учебник[а-яё]*|задач[а-яё]*|лекци[а-яё]*|учебн[а-яё]*\s+пример[а-яё]*)\b")
MATH_METHOD = rx(r"\b(?:линейн[а-яё]*\s+программировани[а-яё]*|математическ[а-яё]*\s+(?:модел[а-яё]*|метод[а-яё]*|оптимизаци[а-яё]*))\b")
STAGE_SMOKE = rx(r"\b(?:сценическ[а-яё]*\s+дым[а-яё]*|дымов[а-яё]*\s+машин[а-яё]*|генератор[а-яё]*\s+туман[а-яё]*)\b")
ACTUAL_HARM = rx(r"\b(?:пожар[а-яё]*|возгорани[а-яё]*|горел[а-яё]*|погиб[а-яё]*|пострада[а-яё]*|эвакуир[а-яё]*|крушени[а-яё]*)\b")
REDUCTION = rx(r"\b(?:(?:цен[а-яё]*|тариф[а-яё]*|стоимост[а-яё]*)\s+(?:[а-яё]+\s+){0,2}(?:сниз[а-яё]*|сократи[а-яё]*|уменьши[а-яё]*)|"
               r"(?:сниз[а-яё]*|сократи[а-яё]*|уменьши[а-яё]*)\s+(?:[а-яё]+\s+){0,2}(?:цен[а-яё]*|тариф[а-яё]*|стоимост[а-яё]*)|подешев[а-яё]*)\b")
INCREASE = rx(r"\b(?:подорож[а-яё]*|повышени[а-яё]*|рост\s+(?:цен|тарифов)|(?:цен[а-яё]*|тариф[а-яё]*)\s+вырос[а-яё]*)\b")


def local_sentence(text, start, end):
    lo=max(0,start-250);hi=min(len(text),end+350)
    boundary=rx(r'[.!?;](?=\s|$)|\n')
    before=list(boundary.finditer(text[lo:start]))
    left=lo+(before[-1].end() if before else 0)
    following=boundary.search(text[end:hi])
    right=end+following.start() if following else hi
    return text[left:right]


def prepare_context(title,text):
    """One bounded pass per document; do not rescan 200k characters per hit."""
    result={'objects':set(),'positions':{'title':[],'text':[]},'references':{'title':[],'text':[]}}
    if not re.search(VAGUE_CAUSE,title+'\n'+text,re.I):return result
    for field,value in (('title',title),('text',text)):
        for cause in CONCRETE_CAUSE.finditer(value):
            prefix=value[max(0,cause.start()-65):cause.start()]
            if re.search(r'\bне\s+(?:(?:из-за|вследствие|после|стал[а-яё]*|явля[а-яё]*|подтвердил[а-яё]*|подтвержден[а-яё]*)\s+(?:[а-яё]+\s+){0,2})?$',prefix,re.I):continue
            explanation=local_sentence(value,*cause.span())
            if not EXPLICIT_CAUSE.search(explanation):continue
            result['objects'].update(m[0].casefold()[:4] for m in EVENT_OBJECT.finditer(explanation))
            result['positions'][field].append(cause.start())
            if re.search(r'\b(?:речь\s+ид[её]т|име[а-яё]*\s+в\s+виду)\b',explanation,re.I):
                result['references'][field].append(cause.start())
    return result


def legacy_allowed(rule_id, text, start, end):
    """Narrow exclusions apply to a matched phrase, not the whole publication."""
    fragment=text[start:end].casefold().replace('ё','е')
    sentence=local_sentence(text,start,end)
    if rule_id=='lex.euph.incident':
        if 'жестк' in fragment and TRAINING.search(sentence) and not ACTUAL_HARM.search(sentence):return False
        if 'задымлен' in fragment and STAGE_SMOKE.search(sentence) and not ACTUAL_HARM.search(sentence):return False
    if rule_id=='lex.euph.economy':
        if MATH_LESSON.search(sentence) and MATH_METHOD.search(sentence):return False
        if 'корректиров' in fragment and re.search(r'цен|тариф|стоимост',fragment):
            reductions=[m for m in REDUCTION.finditer(sentence) if not re.search(r'\bне\b',m[0],re.I) and not re.search(r'\bне\s+(?:[а-яё]+\s+)?$',sentence[max(0,m.start()-22):m.start()],re.I)]
            if reductions and not INCREASE.search(sentence):return False
    return True


def _spec(key, category, pattern, label, explanation, question, fields=('title','text'), kind='newspeak'):
    return dict(id=key,category=category,pattern=pattern,label=label,explanation=explanation,
                review_question=question,fields=fields,context_requirement=kind)


RULE_SPECS=(
    _spec('newspeak.economic_adjustment','euphemism_dysphemism',ECONOMY,'Смягчающее описание экономических изменений',
          'Использован непрямой оборот об экономике, налогах или снабжении. Он может делать последствия менее заметными. Сам термин не подтверждает ухудшение или обман.',
          'Что изменится для людей и организаций? Названы ли ставки, суммы, сроки, объём поставок или производства?'),
    _spec('newspeak.compensation_adjustment','euphemism_dysphemism',r'\bкорректировк[а-яё]*\s+вознаграждени[а-яё]*\b','Непрямое обозначение удержания или санкции',
          'Изменение вознаграждения связано с нарушением или удержанием, но описано общим словом. Проверьте фактический размер и основание изменения.',
          'Это штраф, удержание, отмена премии или другое изменение? Где указаны условия и суммы?'),
    _spec('newspeak.digital_restriction','euphemism_dysphemism',DIGITAL,'Техническое обозначение ограничения доступа',
          'В сообщении о связи или интернет-сервисе использовано техническое обозначение воздействия или ожидания. Оно не объясняет само по себе, что именно недоступно и на какой срок.',
          'Какие функции ограничены, кем, на какой срок и на каком основании?'),
    _spec('newspeak.opaque_event_cause','rhetorical_context',VAGUE_CAUSE,'Неконкретное объяснение причины события',
          'Нарушение работы объекта объяснено общим оборотом; связанное конкретное описание причины в проверенном тексте не распознано. Это запрос к подробностям, а не вывод о скрытой атаке или виновнике.',
          'Что произошло с объектом? Есть ли в публикации конкретное объяснение причины и ссылка на источник?'),
    _spec('clickbait.withheld_reaction','clickbait',r'\bотреагирова[а-яё]*\s+на\b','Существо реакции оставлено за заголовком',
          'Заголовок сообщает о реакции, а её содержание распознано только в тексте. Это наблюдение о недосказанности заголовка; умышленный кликбейт не установлен.',
          'Можно ли понять позицию участника из заголовка? Соответствует ли заголовок приведённой реакции?',fields=('title',),kind='newspeak_structure'),
    _spec('clickbait.withheld_item','clickbait',r'\bи\s+ещ[её]\s+од(?:ин|на|но|ного|ной|ну|ном)\s+(?:проект[а-яё]*|фильм[а-яё]*|новинк[а-яё]*|сериал[а-яё]*|книг[а-яё]*|компани[а-яё]*)\b','Неназванный элемент перечня',
          'Один объект назван в заголовке, другой заменён общим обозначением; в тексте распознано дополнительное название. Проверьте, какую информацию предлагает получить переход в материал.',
          'Какой именно объект не назван и почему он существенен для новости?',fields=('title',),kind='newspeak_structure'),
    _spec('clickbait.withheld_method','clickbait',r'\b(?:раскрыл[а-яё]*|назвал[а-яё]*|рассказал[а-яё]*)\s+(?:(?:всего|лишь|только)\s+)?(?:один|этот|простой|неожиданный|секретный)\s+(?:способ|секрет|при[её]м)[а-яё]*\b','Обещание раскрыть неназванный способ',
          'В заголовке обещан способ или секрет без его содержания; конкретное действие распознано в тексте. Такая конструкция может побуждать открыть материал, но сама по себе не доказывает манипуляцию.',
          'Что именно предлагается сделать и почему это не сообщено в заголовке?',fields=('title',),kind='newspeak_structure'),
)
LABELS={spec['id']:spec['label'] for spec in RULE_SPECS}


def rule_applies(rule_id, field, text, start, end, other='', prepared=None):
    fragment=text[start:end].casefold().replace('ё','е')
    sentence=local_sentence(text,start,end)
    near=text[max(0,start-160):min(len(text),end+180)]
    if MATH_LESSON.search(sentence) and MATH_METHOD.search(sentence):return False
    if rule_id=='newspeak.economic_adjustment':
        if 'компактн' in fragment:return bool(re.search(r'\b(?:зерн|пшениц|аграр|сельхоз|сбор[а-яё]*\s+урожа)[а-яё]*',near,re.I))
        if 'управляем' in fragment and re.search(r'\b(?:газ|воздух|двигател|цилиндр|файл|изображени|архив|пружин|пресс)[а-яё]*\b',sentence,re.I):return False
        return bool(PUBLIC_ECONOMY.search(sentence))
    if rule_id=='newspeak.compensation_adjustment':
        return bool(re.search(r'\b(?:штраф[а-яё]*|нарушени[а-яё]*|удержани[а-яё]*|проступ[а-яё]*|опоздани[а-яё]*|снижени[а-яё]*)\b',sentence,re.I))
    if rule_id=='newspeak.digital_restriction':
        return bool(DIGITAL_CONTEXT.search(near)) and not LITERAL_COOLING.search(sentence)
    if rule_id=='newspeak.opaque_event_cause':
        disruptions=[m for m in DISRUPTION.finditer(near) if not re.search(r'\b(?:не|без|никаких|нет)\s+(?:[а-яё]+\s+)?$',near[max(0,m.start()-30):m.start()],re.I)]
        if not (EVENT_OBJECT.search(near) and disruptions):return False
        # Search complete input once, using related object or nearby cause.
        from bisect import bisect_left
        if prepared is None:
            prepared=prepare_context(text,other) if field=='title' else prepare_context(other,text)
        objects={m[0].casefold()[:4] for m in EVENT_OBJECT.finditer(near)}
        if objects & prepared['objects']:return False
        positions=prepared['positions'][field]
        at=bisect_left(positions,start)
        if any(abs(p-start)<450 for p in positions[max(0,at-1):at+1]):return False
        if field=='title' and any(p<450 for p in prepared['references']['text']):return False
        return True
    return False


QUOTED=rx(r'[«“"]([^»”"\n]{2,100})[»”"]')
REACTION=rx(r'\b(?:осудил[а-яё]*|поддержал[а-яё]*|отклонил[а-яё]*|отверг[а-яё]*|потребовал[а-яё]*|назвал[а-яё]*|заявил[а-яё]*(?=\s*[:—-])|сказал[а-яё]*(?=\s*[:—-]))\b')
METHOD=rx(r'\b(?:рекомендовал[а-яё]*|посоветовал[а-яё]*|предложил[а-яё]*)\s*[:—-]?\s*(?:[а-яё-]+\s+){0,2}(?:делать|пить|есть|снизить|увеличить|гулять|спать|отказаться|убрать|добавить|проветривать|использовать|ограничить)\b')
STRUCTURAL={s['id']:(s,rx(s['pattern'])) for s in RULE_SPECS if s['context_requirement']=='newspeak_structure'}


def _name_key(value):
    value=value.casefold().replace('ё','е')
    def stem(match):
        word=match[0];root=re.sub(r'(?:ами|ями|ах|ях|ом|ем|ой|ей|а|я|у|ю|е|и|ы)$','',word)
        return root if len(root)>=3 else word
    return re.sub(r'[а-яё]+',stem,value)


def headline_signals(title,text):
    """A headline and a concrete related lead are both required; no verb blacklist."""
    lead=text[:1600]
    title_names={_name_key(m[1]) for m in QUOTED.finditer(title)}
    for key,(spec,pattern) in STRUCTURAL.items():
        match=pattern.search(title)
        if not match:continue
        if re.search(r'\bне\s*$',title[max(0,match.start()-20):match.start()],re.I):continue
        body=None
        if key=='clickbait.withheld_item':
            if not title_names or title[match.end():].strip(' .!?,:;—-'):continue
            named=list(QUOTED.finditer(lead))
            for candidate in named:
                if _name_key(candidate[1]) in title_names:continue
                if any(_name_key(old[1]) in title_names and 0<=candidate.start()-old.end()<=160
                       and '\n\n' not in lead[old.end():candidate.start()]
                       and re.search(r',|\b(?:и|ещ[её]|втор[а-яё]*)\b',lead[old.end():candidate.start()],re.I)
                       for old in named):
                    body=candidate;break
        elif key=='clickbait.withheld_reaction':
            if QUOTED.search(title) or REACTION.search(title) or re.search(r'[:]|\b(?:назвав|осудив|поддержав|потребовав|заявив|сочли|сч[её]л)\b',title,re.I):continue
            prefix={w.casefold()[:5] for w in re.findall(r'[а-яё]{3,}',title[:match.start()],re.I) if w.casefold() not in {'это','снова','вновь','сегодня','первым','первой'}}
            topic={w.casefold()[:5] for w in re.findall(r'[а-яё]{3,}',title[match.end():],re.I)}
            for reaction in REACTION.finditer(lead):
                if re.search(r'\bне\s*$',lead[max(0,reaction.start()-20):reaction.start()],re.I):continue
                sent=local_sentence(lead,*reaction.span())
                terms={w.casefold()[:5] for w in re.findall(r'[а-яё]{3,}',sent,re.I)}
                if prefix&terms and topic&terms:
                    body=reaction;break
        else:
            if QUOTED.search(title) or METHOD.search(title) or re.search(r'[:—–]',title[match.end():]):continue
            prefix={w.casefold()[:5] for w in re.findall(r'[а-яё]{3,}',title[:match.start()],re.I)}
            for method in METHOD.finditer(lead):
                if re.search(r'\bне\s*$',lead[max(0,method.start()-20):method.start()],re.I):continue
                sent=local_sentence(lead,*method.span())
                if prefix&{w.casefold()[:5] for w in re.findall(r'[а-яё]{3,}',sent,re.I)}:
                    body=method;break
        if body:
            yield {'rule_id':key,'title_span':match.span(),'body_span':body.span()}


def promise_spans(text):
    return list(PROMISE.finditer(text))


COUNT_WORDS={word:str(number) for number,forms in enumerate(('ноль нуля','один одна одного','два две двух','три трех трёх','четыре четырех четырёх','пять пяти','шесть шести','семь семи','восемь восьми','девять девяти','десять десяти','одиннадцать','двенадцать','тринадцать','четырнадцать','пятнадцать','шестнадцать','семнадцать','восемнадцать','девятнадцать','двадцать')) for word in forms.split()}
COUNT_PATTERN=r'(?:\d+|'+ '|'.join(COUNT_WORDS)+r')\b'
CLARIFICATION=rx(r'\b(?:(?:причин[а-яё]*)(?:\s+(?:пожара|аварии|происшествия|инцидента|взрыва|сбоя|отключения|повреждения|остановки|катастрофы|задымления)){0,2}\s*(?:[:—-]|(?:стал[а-яё]*|оказал[а-яё]*|явля[а-яё]*)\s+)|'
                 r'(?:установлено|установили|выяснилось)\s*,?\s*что|(?:погиб[а-яё]*|пострада[а-яё]*|ранен[а-яё]*)\s+'+COUNT_PATTERN+r'|'
                 r'(?:пострадавших|погибших)\s+нет\b)')


def detail_matches(text):
    """Return bounded factual-looking clauses; their truth is not established."""
    for match in CLARIFICATION.finditer(text):
        start=match.start()
        end=min(len(text),start+260)
        stop=re.search(r'[.!?\n](?:\s|$)',text[match.end():end])
        if stop:end=match.end()+stop.start()
        clause=text[start:end].strip()
        tail=text[match.end():end].strip(' :—-')
        if (len(tail)<3 and not re.search(r'\bнет\b|\d',match[0])) or PROMISE.search(clause):continue
        if re.search(r'\b(?:уточня[а-яё]*|выясня[а-яё]*|устанавлива[а-яё]*|неясн[а-яё]*|непонятн[а-яё]*|нет\s+(?:данных|информации)|не\s+сообща[а-яё]*)\b',clause,re.I):continue
        if re.search(r'\b(?:не\s+(?:установлен[а-яё]*|выяснен[а-яё]*|известн[а-яё]*)|неизвестн[а-яё]*|будет\s+установлен[а-яё]*)\b',clause,re.I):continue
        if re.match(r'причин',match[0],re.I):
            key=('cause',tuple(COUNT_WORDS.get(w,w) for w in re.findall(r'\w+',tail.casefold().replace('ё','е'))))
        elif re.match(r'(?:погиб|пострада|ранен)',match[0],re.I):
            numbers=re.findall(r'\d+|[а-яё]+',match[0].casefold().replace('ё','е'))
            count='0' if 'нет' in numbers else next((COUNT_WORDS.get(w,w) for w in numbers if w.isdigit() or w in COUNT_WORDS),None)
            kind='deaths' if match[0].casefold().startswith('погиб') else 'affected' if match[0].casefold().startswith('пострад') else 'injured'
            key=(kind,count)
        else:
            key=('statement',tuple(re.findall(r'\w+',clause.casefold().replace('ё','е'))))
        yield {'start':start,'end':end,'quote':text[start:end],'key':key}


def clarification_delta(before,after):
    promises=promise_spans(before)
    if not promises:return None
    old={d['key'] for d in detail_matches(before)}
    detail=next((d for d in detail_matches(after) if d['key'] not in old),None)
    if not detail:return None
    promise=promises[0]
    return {'before_span':promise.span(),'after_span':(detail['start'],detail['end']),
            'promise_quote':promise[0],'detail_quote':detail['quote']}


def follow_up_observation(versions):
    """Only saved versions of the same extractor, never a claim about all coverage."""
    from datetime import datetime
    if len(versions)<2:return None
    current=versions[-1];segment=[]
    for row in reversed(versions):
        if row['extractor_version']!=current['extractor_version']:break
        segment.append(row)
    segment.reverse()
    first_index=next((index for index,row in enumerate(segment[:-1]) if PROMISE.search(row['text'] or '')),None)
    if first_index is None:return None
    first=segment[first_index]
    try:
        start=datetime.fromisoformat(first['retrieved_at'].replace('Z','+00:00'))
        end=datetime.fromisoformat(current['retrieved_at'].replace('Z','+00:00'))
        gap=(end-start).total_seconds()
    except (ValueError,TypeError,OverflowError):return None
    if gap<0:return None
    delta=None;observed_at=current['retrieved_at']
    # Inspect intermediate snapshots too: a detail may later have been removed.
    for row in segment[first_index+1:]:
        candidate=clarification_delta(first['text'] or '',row['text'] or '')
        if not candidate:continue
        try:observed=datetime.fromisoformat(row['retrieved_at'].replace('Z','+00:00'))
        except (ValueError,TypeError,OverflowError):continue
        try:
            if not start<=observed<=end:continue
        except TypeError:continue
        delta=candidate;observed_at=row['retrieved_at'];break
    if delta:status='details_added'
    elif gap>=1800 and PROMISE.search(current['text'] or ''):status='not_observed'
    else:return None
    return {'status':status,'first_at':first['retrieved_at'],'observed_at':observed_at,
            'saved_versions_only':True,'truth_checked':False,
            'promise_quote':PROMISE.search(first['text'])[0],
            'detail_quote':delta['detail_quote'] if delta else None}


def framing_cues(title,text=''):
    """Reuse guarded observations in PRO without declaring different facts."""
    for field,value,other in (('title',title[:300],text),('text',text[:2500],title)):
        for spec in RULE_SPECS:
            if spec['id'] not in {'newspeak.economic_adjustment','newspeak.digital_restriction','newspeak.opaque_event_cause'}:continue
            match=next((candidate for candidate in rx(spec['pattern']).finditer(value) if rule_applies(spec['id'],field,value,*candidate.span(),other)),None)
            if not match:continue
            key,label={'newspeak.economic_adjustment':('economic_indirect','Непрямое экономическое обозначение'),
                       'newspeak.digital_restriction':('digital_indirect','Техническое обозначение ограничения'),
                       'newspeak.opaque_event_cause':('cause_unspecified','Неконкретное описание причины')}[spec['id']]
            yield {'id':key,'label':label,'priority':88,'explanation':spec['explanation'],
                   'evidence':{'field':field,'start':match.start(),'end':match.end(),'quote':match[0]}}
