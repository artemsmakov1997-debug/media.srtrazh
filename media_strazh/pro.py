"""Bounded, evidence-only public comparisons and recorded revisions."""
from collections import defaultdict
from datetime import datetime
from difflib import SequenceMatcher
import re
from .sources import SOURCES
from .newspeak import follow_up_observation
from .meaning import (VERSION as MEANING_VERSION, event_words, word_key, framing_profile,
                      evidence_parts, profile_evidence, substantive_revision)

STOP = {'после','перед','через','будет','будут','который','также','этого','сообщили','заявил','назвал','самыми','самые','странами','страны','мире','мира'}
TOPICS = (
    ('Война и безопасность',r'\b(?:войн|военн|всу|удар|ракет|дрон|мобилиз|плен|перемири|обстрел|оккупац|аннекси)[а-яё]*\b'),
    ('Санкции и международные решения',r'\b(?:санкци|нато|дипломат|ультиматум|переговор|мирн[а-яё]*\s+соглашени|оборонн[а-яё]*\s+союз)[а-яё]*\b'),
    ('Права и свободы',r'\b(?:политзаключ|репресси|цензур|иноагент|политическ[а-яё]*\s+преследован|запрет[а-яё]*\s+(?:партии|сми|митинг)|приговор|протест)[а-яё]*\b'),
    ('Налоги и социальная политика',r'\b(?:налог|пенси|бюджет|тариф)[а-яё]*\b'),
    ('Выборы и власть',r'\b(?:выбор(?:ы|ов|ам|ами|ах)|референдум[а-яё]*|отставк[а-яё]*|импичмент[а-яё]*|парламент[а-яё]*|госпереворот[а-яё]*)\b'),
)
def political_topic(title):
    for name,pattern in TOPICS:
        if not re.search(pattern,title,re.I):continue
        if name=='Налоги и социальная политика' and not re.search(r'\b(?:правительств|министерств|минфин|министр|Госдум|депутат|парламент|президент|губернатор|власт|закон|реформ)[а-яё]*\b',title,re.I):continue
        if name=='Война и безопасность':
            literal=re.search(r'\b(?:футбол|матч|бокс|теннис|пенальти|шайб|мороз|погод|космодром|орбит|космическ)[а-яё]*\b',title,re.I)
            military=re.search(r'\b(?:войн|военн|всу|обстрел|мобилиз|плен|оккупац|аннекси|перемири)[а-яё]*\b',title,re.I)
            if literal and not military:continue
        return name
    return None

def token_key(word):
    word=word.lower().replace('ё','е')
    if word in {'рф','россия','россии','россию','россией'}:return 'россия'
    if word in {'сша','соединенные'}:return 'сша'
    root=re.sub(r'(?:иями|ами|ого|ему|ому|ыми|ими|иях|ах|ях|ов|ев|ом|ем|ый|ий|ой|ая|яя|ое|ее|ую|юю|ые|ие|ы|и|а|я|у|ю|е|о)$','',word)
    return root if len(root)>=4 else word

def words(title):
    return event_words(title)

def fragments(before, after):
    # Limit both computation and public reproduction. Include the first change.
    prefix=0
    while prefix<min(len(before),len(after)) and before[prefix]==after[prefix]:prefix+=1
    offset=max(0,prefix-400)
    a=re.findall(r'\s+|[^\s]+',before[offset:offset+12000])
    b=re.findall(r'\s+|[^\s]+',after[offset:offset+12000])
    matcher=SequenceMatcher(None,a,b,autojunk=True)
    changes=[op for op in matcher.get_opcodes() if op[0]!='equal']
    if not changes:return [],[]
    _,i,j,k,l=changes[0]
    a0,b0=max(0,i-12),max(0,k-12)
    a1,b1=min(len(a),max(j,i+24),a0+100),min(len(b),max(l,k+24),b0+100)
    def segments(side):
        result=[];remaining=600
        for tag,x,y,u,v in matcher.get_opcodes():
            start,end,lo,hi=(x,y,a0,a1) if side==0 else (u,v,b0,b1)
            start,end=max(start,lo),min(end,hi)
            if end>start and remaining:
                text=''.join((a if side==0 else b)[start:end])[:remaining]
                result.append({'text':text,'changed':tag!='equal'});remaining-=len(text)
        return result
    return segments(0),segments(1)

def headline_parts(title, common):
    # The common-vocabulary argument is retained for older callers. Different
    # words alone no longer become editorial accents.
    profile=framing_profile(title)
    return evidence_parts(title,profile_evidence(profile),'title')

def revision_content(text, telegram=False):
    # Forward-source attribution belongs to the preview wrapper, not the post.
    if telegram:text=re.sub(r'^Forwarded from[^\n]*(?:\n|$)','',text,flags=re.I)
    text=re.sub(r'\n(?:Подписаться на канал|Подписывайтесь на наш канал|Читайте нас в Telegram)[^\n]*\s*$','',text,flags=re.I)
    return re.sub(r'\s+',' ',text).strip()

def comparison_text_parts(text, phrases):
    """Highlight title-comparison vocabulary in the saved body, without inventing evidence."""
    accents={token_key(p['text']):p.get('explanation') for p in phrases
             if p['changed'] and re.fullmatch(r'\w+',p['text'])}
    result=[]
    for match in re.finditer(r'\w+|\W+',text):
        key=token_key(match.group())
        part={'text':match.group(),'changed':key in accents}
        if accents.get(key):part['explanation']=accents[key]
        if result and not part['changed'] and not result[-1]['changed']:
            result[-1]['text']+=part['text']
        else:result.append(part)
    return result

def _profile_key(profile):
    return profile['focus'],tuple((a['id'],a['evidence']['field']) for a in profile['accents'])


def _comparison_axes(items):
    axes={}
    for item in items:
        for accent in item['accents']:
            axis='territorial_control' if accent['id'] in {'occupation','liberation'} else 'evaluation' if accent['id'] in {'negative_evaluation','positive_evaluation'} else 'stance' if accent['id'] in {'support','opposition'} else 'economic_language' if accent['id'] in {'economic_indirect','economic_direct'} else accent['id']
            label={'territorial_control':'Обозначение территориального контроля','evaluation':'Оценка события','stance':'Отношение к решению','economic_language':'Изложение экономических последствий'}.get(axis,accent['label'])
            axes.setdefault(axis,{'id':axis,'label':label,'items':{}})['items'].setdefault(item['source_id'],accent)
    result=[]
    if len({item['focus'] for item in items})>1:
        # Both texts may mention the same consequences and justification, but
        # foreground them differently. Presence alone misses that contrast.
        result.append({'id':'primary_focus','label':'Главный акцент','items':[
            {'source':item['source'],'source_id':item['source_id'],'accent':item['focus'],
             'evidence':item['accents'][0]['evidence'] if item['accents'] else None}
            for item in items]})
    for axis in axes.values():
        values=[]
        for item in items:
            accent=axis['items'].get(item['source_id'])
            values.append({'source':item['source'],'source_id':item['source_id'],
                           'accent':accent['label'] if accent else 'Акцент текущих правил не выделен',
                           'accent_id':accent['id'] if accent else None,
                           'evidence':accent['evidence'] if accent else None})
        signatures={(v['accent_id'],v['evidence']['field'] if v['evidence'] else None) for v in values}
        if len(signatures)>1:result.append({'id':axis['id'],'label':axis['label'],'items':values})
    return result[:5]


def pro_snapshot(store):
    rows=store.db.execute('''SELECT a.id,a.source_id,r.id AS revision_id,r.title,r.text,r.canonical_url,
        r.published_at,r.retrieved_at,r.extractor_version FROM articles a JOIN revisions r ON r.article_id=a.id
        WHERE a.id IN (SELECT article_id FROM revisions GROUP BY article_id HAVING count(*)>1)
        ORDER BY r.retrieved_at DESC,r.id DESC LIMIT 20000''').fetchall()
    by_article=defaultdict(list)
    for row in rows:by_article[row['id']].append(row)
    history=[];filtered_revisions=0
    for versions in by_article.values():
        versions.sort(key=lambda row:(row['retrieved_at'],row['revision_id']))
        current=versions[-1];source=SOURCES.get(current['source_id'])
        if not source:continue
        pairs=[]
        for old,new in zip(versions,versions[1:]):
            if old['extractor_version']!=new['extractor_version']:continue
            fields=(('title',revision_content(old['title']),revision_content(new['title'])),
                    ('text',revision_content(old['text'],source.platform=='telegram'),revision_content(new['text'],source.platform=='telegram')))
            for kind,before,after in fields:
                if before==after:continue
                change=substantive_revision(before,after)
                if not change:
                    filtered_revisions+=1;continue
                pairs.append({**change,'before_at':old['retrieved_at'],'after_at':new['retrieved_at'],
                              'kind':kind,'title':new['title'][:250]})
        if pairs:
            item={'source':source.name,'source_id':source.id,'url':current['canonical_url'],'versions':pairs[-5:]}
            observation=follow_up_observation(versions)
            if observation:item['follow_up']=observation
            history.append(item)
    latest_rows=store.db.execute('''SELECT a.source_id,r.id AS revision_id,r.title,substr(r.text,1,2500) AS lead,
        r.canonical_url,r.published_at FROM articles a JOIN revisions r ON r.id=a.current_revision_id
        WHERE r.title<>'' OR r.text<>'' ORDER BY r.retrieved_at DESC,r.id DESC LIMIT 4000''').fetchall()
    latest=[]
    for raw in latest_rows:
        source=SOURCES.get(raw['source_id'])
        if not source:continue
        row=dict(raw);title=row['title'].strip()
        if not title and source.platform=='telegram':
            lines=[line.strip() for line in row['lead'].splitlines() if line.strip()]
            if lines and lines[0].lower().startswith('forwarded from'):lines=lines[1:]
            title=lines[0] if lines else ''
            if len(title)>250:title=title[:250].rsplit(' ',1)[0]
            row['title_source']='post_excerpt'
        else:row['title_source']='headline'
        if not title:continue
        row['title']=title[:250]
        row['topic']=political_topic(row['title']) or political_topic(row['lead'][:500])
        if not row['topic']:continue
        row['keys']=words(row['title']+' '+row['lead'][:400]);row['title_keys']=words(row['title'])
        row['profile']=framing_profile(row['title'],row['lead'])
        try:row['timestamp']=datetime.fromisoformat(row['published_at']).timestamp()
        except (ValueError,TypeError,OverflowError):continue
        latest.append((row,source))
    inverted=defaultdict(set)
    for index,(row,source) in enumerate(latest):
        for key in row['keys']:inverted[key].add(index)
    stories=[];used=set()
    for i,(anchor,source) in enumerate(latest):
        if i in used or len(anchor['keys'])<3:continue
        counts=defaultdict(int)
        for key in anchor['keys']:
            for j in inverted[key]:
                if j>i and j not in used:counts[j]+=1
        candidates=sorted((j for j,count in counts.items() if count>=2),key=lambda j:(-counts[j],j))
        group=[(anchor,source)];publishers={source.publisher};indices=[i]
        for j in candidates:
            other,other_source=latest[j]
            if other_source.publisher in publishers or abs(anchor['timestamp']-other['timestamp'])>86400:continue
            if other['topic']!=anchor['topic']:continue
            shared=anchor['keys']&other['keys']
            if len(shared)<3:
                # A concrete named location plus an event can be enough when
                # one outlet foregrounds casualties and another justification.
                named=lambda title:{word_key(m.group()) for m in re.finditer(r'(?<=\s)[А-ЯЁ][а-яё]{3,}',title)}
                if not (named(anchor['title'])&named(other['title'])&shared):continue
            if max(len(shared)/len(anchor['keys']|other['keys']),len(anchor['title_keys']&other['title_keys'])/len(anchor['title_keys']|other['title_keys']))<.25:continue
            if len(anchor['title_keys']&other['title_keys'])<2:continue
            if _profile_key(anchor['profile'])==_profile_key(other['profile']):continue
            a_numbers=re.findall(r'\d+',anchor['title']);b_numbers=re.findall(r'\d+',other['title'])
            if a_numbers and b_numbers and a_numbers!=b_numbers:continue
            group.append((other,other_source));publishers.add(other_source.publisher);indices.append(j)
            if len(group)==6:break
        if len(group)<2:continue
        items=[]
        for row,item_source in group:
            profile=row['profile'];evidence=profile_evidence(profile)
            items.append({'source':item_source.name,'source_id':item_source.id,'url':row['canonical_url'],
                          'published_at':row['published_at'],'title':row['title'],'title_source':row['title_source'],
                          'revision_id':row['revision_id'],'focus':profile['focus'],'focus_explanation':profile['explanation'],
                          'accents':profile['accents'],'phrases':evidence_parts(row['title'],evidence,'title')})
        axes=_comparison_axes(items)
        if not axes:continue
        used.update(indices)
        stories.append({'topic':anchor['topic'],'contrast':len(axes),'title':anchor['title'],
                        'method':MEANING_VERSION,'comparison':axes,'items':items})
        if len(stories)==40:break
    history.sort(key=lambda item:item['versions'][-1]['after_at'],reverse=True)
    stories.sort(key=lambda item:(item['contrast'],len(item['items'])),reverse=True)
    for story in stories[:8]:
        for item in story['items']:
            row=store.db.execute('SELECT text FROM revisions WHERE id=?',(item.pop('revision_id'),)).fetchone()
            text=row['text'] or '';item['text']=text
            evidence=[{**a['evidence'],'explanation':a['label']+': '+a['explanation']} for a in item['accents']]
            item['text_phrases']=evidence_parts(text,evidence,'text')
    return {'schema_version':'pro-evidence-2.0','meaning_version':MEANING_VERSION,
            'stories':stories[:8],'history':history[:20],
            'history_policy':{'only_substantive':True,'unpublished_editorial_or_ambiguous':filtered_revisions}}
