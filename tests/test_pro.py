import sqlite3
import unittest
from media_strazh.pro import pro_snapshot,fragments,headline_parts,political_topic,comparison_text_parts
class ProTests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row
  self.db.executescript('CREATE TABLE articles(id INTEGER,source_id TEXT,current_revision_id INTEGER); CREATE TABLE revisions(id INTEGER,article_id INTEGER,title TEXT,text TEXT,canonical_url TEXT,published_at TEXT,retrieved_at TEXT,extractor_version TEXT);')
 def add(self,id,source,title,time='2026-11-19T10:00:00+00:00',article=None,extractor='v1'):
  article=article or id
  if not self.db.execute('SELECT 1 FROM articles WHERE id=?',(article,)).fetchone():self.db.execute('INSERT INTO articles(id,source_id) VALUES (?,?)',(article,source))
  self.db.execute('UPDATE articles SET current_revision_id=? WHERE id=?',(id,article))
  self.db.execute('INSERT INTO revisions VALUES (?,?,?,?,?,?,?,?)',(id,article,title,'Основной текст', 'https://tass.ru/test',time,time,extractor))
 def test_empty(self):self.assertEqual(pro_snapshot(self)['history'],[])
 def test_related_headlines_distinct_publishers(self):
  self.add(1,'tass','Германия поддержала новые санкции против России из-за войны')
  self.add(2,'ria','Германия назвала новые санкции против России ответом на войну')
  self.assertEqual(len(pro_snapshot(self)['stories']),1)

 def test_comparison_publishes_full_saved_body_and_exact_highlight_segments(self):
  self.add(1,'tass','Германия поддержала новые санкции против России из-за войны')
  self.add(2,'ria','Германия назвала новые санкции против России ответом на войну')
  text='Германия поддержала новые санкции.\n'+('Дополнительный абзац. '*600)+'Конец доступного текста <script>.'
  self.db.execute('UPDATE revisions SET text=? WHERE id=1',(text,))
  item=next(i for i in pro_snapshot(self)['stories'][0]['items'] if i['source']=='ТАСС')
  self.assertEqual(item['text'],text)
  self.assertEqual(''.join(p['text'] for p in item['text_phrases']),text)
  self.assertTrue(any(p['changed'] and 'поддержала' in p['text'] and p.get('explanation') for p in item['text_phrases']))
  self.assertEqual(item['focus'],'Поддержка решения')
  self.assertNotIn('revision_id',item)

 def test_body_comparison_marks_only_title_accents_and_preserves_text(self):
  text='Эксперты предупредили о катастрофе.\nОбычная строка.'
  parts=comparison_text_parts(text,[{'text':'катастрофа','changed':True,'explanation':'Прогноз требует проверки.'},{'text':'Эксперты','changed':False}])
  self.assertEqual(''.join(p['text'] for p in parts),text)
  marked=[p for p in parts if p['changed']]
  self.assertEqual([p['text'] for p in marked],['катастрофе'])
  self.assertEqual(marked[0]['explanation'],'Прогноз требует проверки.')
 def test_same_publisher_or_different_numbers_do_not_group(self):
  self.add(1,'tass','На Северном мосту закроют 2 полосы движения')
  self.add(2,'tass_telegram','На Северном мосту закроют 2 полосы движения')
  self.add(3,'ria','На Северном мосту закроют 3 полосы движения')
  self.assertEqual(pro_snapshot(self)['stories'],[])
 def test_real_versions_and_extractor_guard(self):
  self.add(1,'tass','Мост полностью закроют')
  self.add(2,'tass','На мосту закроют две полосы',time='2026-11-19T12:00:00+00:00',article=1)
  report=pro_snapshot(self);self.assertEqual(len(report['history']),1)
  version=report['history'][0]['versions'][0]
  self.assertEqual(''.join(x['text'] for x in version['after']),'На мосту закроют две полосы')
  self.assertEqual(version['before_at'],'2026-11-19T10:00:00+00:00')
  self.db.execute("UPDATE revisions SET extractor_version='v2' WHERE id=2")
  self.assertEqual(pro_snapshot(self)['history'],[])
 def test_diff_bounded_and_empty(self):
  self.assertEqual(fragments('same','same'),([],[]))
  a,b=fragments('x'*1000,'y'*1000)
  self.assertLessEqual(sum(len(s['text']) for s in b),600)

 def test_word_diff_keeps_long_unchanged_context_readable(self):
  before=('Сохраняется обычное движение. '*30)+' Работы завершатся до конца недели.'
  after=before.replace('до конца недели','до 4 декабря')
  old,new=fragments(before,after)
  self.assertTrue(any(x['changed'] and '4' in x['text'] for x in new))
  self.assertTrue(any(not x['changed'] for x in new))

 def test_late_edit_and_both_fields_remain_visible(self):
  before='Неизменная строка. '*1000+' Старый срок.'
  after=before.replace('Старый срок','Новый срок')
  a,b=fragments(before,after)
  self.assertTrue(any(x['changed'] and 'Новый' in x['text'] for x in b))
  self.add(1,'tass','Погибли два человека')
  self.add(2,'tass','Погибли три человека',time='2026-11-19T12:00:00+00:00',article=1)
  self.db.execute("UPDATE revisions SET text='Переговоры начались утром' WHERE id=1")
  self.db.execute("UPDATE revisions SET text='Переговоры завершились утром' WHERE id=2")
  self.assertEqual({v['kind'] for v in pro_snapshot(self)['history'][0]['versions']},{'title','text'})

 def test_headline_explanations_use_the_existing_detector(self):
  title='Все знают: нас ждёт неминуемая катастрофа'
  parts=headline_parts(title,set(title.lower().split()))
  self.assertEqual(''.join(p['text'] for p in parts),title)
  self.assertTrue(any(p.get('explanation') and p['changed'] for p in parts))

 def test_apolitical_and_cosmetic_political_rewrites_are_excluded(self):
  for id,source,title in [(1,'tass','В городе открыли новый спортивный центр'),(2,'ria','В городе открыли новый спортивный центр для детей'),(3,'aif','Трамп назвал РФ, Китай и США самыми могущественными странами мира'),(4,'vedomosti','Трамп назвал США, Россию и Китай самыми могущественными странами в мире')]:
   self.add(id,source,title)
  self.assertEqual(pro_snapshot(self)['stories'],[])
 def test_old_edits_are_not_hidden_by_recent_single_version_articles(self):
  self.add(1,'tass','Переговоры назначены на 10 часов',time='2026-10-01T10:00:00+00:00')
  self.add(2,'tass','Переговоры назначены на 12 часов',time='2026-10-01T11:00:00+00:00',article=1)
  for id in range(3,1105):self.add(id,'ria','Новая одиночная публикация')
  self.assertEqual(len(pro_snapshot(self)['history']),1)

 def test_topic_words_have_literal_controls(self):
  for title in ('Как сделать правильный выбор автомобиля', 'Футболист нанёс сильный удар по воротам', 'Удар морозов обрушился на город'):
   self.assertIsNone(political_topic(title),title)
  self.assertIsNotNone(political_topic('Выборы президента пройдут осенью'))
  self.assertIsNotNone(political_topic('Военные нанесли удар по аэродрому'))

 def test_stop_words_do_not_become_false_editorial_accents(self):
  parts=headline_parts('Новости мира и спорта',{'новост','спорт'})
  self.assertFalse(any(p['changed'] for p in parts))

 def test_forward_attribution_and_spacing_are_not_publication_edits(self):
  self.add(1,'tass_telegram','')
  self.add(2,'tass_telegram','',time='2026-11-19T12:00:00+00:00',article=1)
  self.db.execute("UPDATE revisions SET text=? WHERE id=1",('Forwarded from\nНовость о переговорах.  Дальше текст.',))
  self.db.execute("UPDATE revisions SET text=? WHERE id=2",('Forwarded from Название канала\nНовость о переговорах.\nДальше текст.',))
  self.assertEqual(pro_snapshot(self)['history'],[])
  self.db.execute("UPDATE revisions SET text=? WHERE id=2",('Forwarded from Название канала\nНовость о завершении переговоров. Дальше текст.',))
  v=pro_snapshot(self)['history'][0]['versions'][0]
  self.assertNotIn('Forwarded', ''.join(x['text'] for x in v['after']))
  self.assertIn('завершении',''.join(x['text'] for x in v['after']))

 def test_tax_policy_compares_indirect_and_direct_descriptions(self):
  self.add(1,'tass','Правительство России объявило налоговую донастройку')
  self.add(2,'ria','Правительство России объявило о повышении налогов')
  report=pro_snapshot(self)
  self.assertEqual(len(report['stories']),1)
  story=report['stories'][0]
  self.assertEqual(story['topic'],'Налоги и социальная политика')
  self.assertIn('economic_language',{axis['id'] for axis in story['comparison']})

 def test_clarification_change_and_saved_version_observation(self):
  self.add(1,'tass','Сообщение о пожаре',time='2026-12-01T10:00:00+00:00')
  self.db.execute("UPDATE revisions SET text='Обстоятельства происшествия уточняются.' WHERE id=1")
  self.add(2,'tass','Сообщение о пожаре',time='2026-12-01T11:00:00+00:00',article=1)
  self.db.execute("UPDATE revisions SET text='Причина пожара — короткое замыкание в проводке.' WHERE id=2")
  item=pro_snapshot(self)['history'][0]
  self.assertEqual(item['follow_up']['status'],'details_added')
  self.assertTrue(item['follow_up']['saved_versions_only'])
  self.assertEqual(item['versions'][0]['significance']['reasons'][0]['id'],'clarification')
  self.assertNotIn('revision_id',item)

 def test_unresolved_promise_is_only_a_saved_version_observation(self):
  self.add(1,'tass','Сообщение о пожаре',time='2026-12-01T10:00:00+00:00')
  self.db.execute("UPDATE revisions SET text='Обстоятельства уточняются. Движение ограничено на 2 полосах.' WHERE id=1")
  self.add(2,'tass','Сообщение о пожаре',time='2026-12-01T11:00:00+00:00',article=1)
  self.db.execute("UPDATE revisions SET text='Обстоятельства уточняются. Движение ограничено на 3 полосах.' WHERE id=2")
  item=pro_snapshot(self)['history'][0]
  self.assertEqual(item['follow_up']['status'],'not_observed')
  self.assertFalse(item['follow_up']['truth_checked'])
