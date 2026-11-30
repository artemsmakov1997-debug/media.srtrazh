import sqlite3
import unittest

from media_strazh.meaning import (framing_profile, evidence_parts, profile_evidence, substantive_revision)
from media_strazh.pro import pro_snapshot


class MeaningTests(unittest.TestCase):
    def test_focus_is_not_a_list_of_different_words(self):
        a = framing_profile('Германия поддержала новые санкции против России из-за войны')
        b = framing_profile('Германия назвала новые санкции против России ответом на войну')
        self.assertEqual(a['focus'], 'Поддержка решения')
        self.assertEqual(b['focus'], 'Обоснование решения')

    def test_same_focus_survives_synonyms(self):
        a = framing_profile('Германия поддержала санкции против России')
        b = framing_profile('ФРГ одобрила ограничения против РФ')
        self.assertEqual(a['signature'], b['signature'])
        self.assertEqual(a['focus'], b['focus'])

    def test_human_impact_and_justification_are_distinct(self):
        a = framing_profile('После удара по Харькову погибли два человека')
        b = framing_profile('Удар по Харькову назвали ответом на обстрел России')
        self.assertEqual(a['focus'], 'Последствия для людей')
        self.assertEqual(b['focus'], 'Обоснование решения')

    def test_evidence_is_exact_and_limited_to_headline_and_lead(self):
        title = '⚡ После удара погибли два человека'
        body = 'Погибли два человека. '+('Обычная строка. '*300)+'На грани катастрофы.'
        profile = framing_profile(title, body)
        self.assertNotIn('risk', profile['signature'])
        for accent in profile['accents']:
            evidence = accent['evidence']; text = title if evidence['field'] == 'title' else body
            self.assertEqual(text[evidence['start']:evidence['end']], evidence['quote'])
        for field, text in [('title', title), ('text', body)]:
            self.assertEqual(''.join(part['text'] for part in evidence_parts(text, profile_evidence(profile), field)), text)

    def test_opposite_positions_are_not_the_same_accent(self):
        a=framing_profile('Германия поддержала санкции против России')
        b=framing_profile('Германия не поддержала санкции против России')
        self.assertIn('support',a['signature'])
        self.assertIn('opposition',b['signature'])
        self.assertNotIn('support',b['signature'])

    def test_freeing_people_is_not_territorial_framing(self):
        profile=framing_profile('Суд освободил политзаключённого после пересмотра приговора')
        self.assertNotIn('liberation',profile['signature'])
        self.assertIn('liberation',framing_profile('Военные освободили город')['signature'])

    def test_no_special_accent_does_not_mean_neutral(self):
        profile = framing_profile('Опубликован документ')
        self.assertEqual(profile['accents'], [])
        self.assertIn('не оценка нейтральности', profile['explanation'])

    def test_editorial_changes_are_excluded(self):
        examples = [
            ('Состоялся прием.', 'Состоялся приём.'),
            ('Россия атаковала Украину.', 'россия атаковала украину.'),
            ('Рф сообщила о решении.', 'Россия сообщила о решении.'),
            ('В Россия прошли выборы.', 'В России прошли выборы.'),
            ('Россия заявила: «Идут переговоры».', 'РФ сообщила: "Идут переговоры".'),
            ('Произашел сбой в городе.', 'Произошёл сбой в городе.'),
            ('Встреча назначена на 30.11.2026.', 'Встреча назначена на 30 ноября 2026.'),
            ('Погибли два человека.', 'Погибли 2 человека.'),
            ('Выделили 10 тысяч рублей.', 'Выделили 10000 рублей.'),
            ('Состоялась  встреча.\nОбсудили вопрос.', 'Состоялась встреча. Обсудили вопрос.'),
            ('Министр заявил о решении.', 'Министр сообщил о решении.'),
        ]
        for before, after in examples:
            with self.subTest(before=before, after=after): self.assertIsNone(substantive_revision(before, after))

    def test_significant_changes_have_specific_reasons(self):
        examples = [
            ('Погибли 2 человека.', 'Погибли 3 человека.', 'numbers'),
            ('Суд подтвердил обвинение.', 'Суд не подтвердил обвинение.', 'negation'),
            ('Украина атаковала Россию.', 'Украину атаковала Россия.', 'participants'),
            ('Переговоры могут завершиться.', 'Переговоры завершатся.', 'certainty'),
            ('Работы закончат 30.11.2026.', 'Работы закончат 01.12.2026.', 'time'),
            ('Мост полностью закрыт.', 'Мост частично закрыт.', 'scope'),
            ('Он подозреваемый по делу.', 'Он обвиняемый по делу.', 'status'),
            ('Переговоры начались.', 'Переговоры завершились.', 'event_status'),
            ('Об этом сообщили источники.', 'Об этом сообщили в ООН.', 'source'),
            ('Город оккупирован.', 'Город освобождён.', 'framing'),
        ]
        for before, after, kind in examples:
            with self.subTest(before=before, after=after):
                result = substantive_revision(before, after)
                self.assertIsNotNone(result)
                self.assertIn(kind, {r['id'] for r in result['significance']['reasons']})
                self.assertTrue(any(p['changed'] for p in result['before'] + result['after']))

    def test_cosmetic_first_change_does_not_hide_late_numeric_edit(self):
        before = 'Состоялся прием. '+('Продолжается обычное движение. '*2000)+' Погибли 2 человека.'
        after = before.replace('прием', 'приём').replace('2 человека', '3 человека')
        result = substantive_revision(before, after)
        self.assertIn('3', ''.join(p['text'] for p in result['after'] if p['changed']))
        self.assertLessEqual(sum(len(p['text']) for p in result['after']), 600)

    def test_late_reversed_roles_show_the_actual_changed_participants(self):
        prefix='Обычный текст без изменений. '*80
        result=substantive_revision(prefix+'Россия атаковала Украину.',prefix+'Россию атаковала Украина.')
        self.assertIsNotNone(result)
        self.assertIn('Украина',''.join(p['text'] for p in result['after'] if p['changed']))
        self.assertLessEqual(sum(len(p['text']) for p in result['after']),600)

    def test_ambiguous_lexical_rewrite_is_not_called_substantive(self):
        self.assertIsNone(substantive_revision('Опубликован материал.', 'Размещена публикация.'))


class ProMeaningIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:'); self.db.row_factory = sqlite3.Row
        self.db.executescript('CREATE TABLE articles(id INTEGER,source_id TEXT,current_revision_id INTEGER); CREATE TABLE revisions(id INTEGER,article_id INTEGER,title TEXT,text TEXT,canonical_url TEXT,published_at TEXT,retrieved_at TEXT,extractor_version TEXT);')

    def tearDown(self): self.db.close()

    def add(self, number, source, title, body='', article=None, time='2026-11-30T10:00:00+00:00'):
        article = article or number
        self.db.execute('INSERT OR IGNORE INTO articles VALUES (?,?,?)', (article, source, number))
        self.db.execute('UPDATE articles SET current_revision_id=? WHERE id=?', (number, article))
        self.db.execute('INSERT INTO revisions VALUES (?,?,?,?,?,?,?,?)', (number, article, title, body, 'https://tass.ru/test', time, time, 'v1'))

    def test_synonyms_alone_do_not_create_a_comparison(self):
        self.add(1, 'tass', 'Германия поддержала санкции против России из-за войны')
        self.add(2, 'ria', 'ФРГ одобрила санкции против РФ вследствие войны')
        self.assertEqual(pro_snapshot(self)['stories'], [])

    def test_framing_comparison_contains_sources_and_exact_supporting_clauses(self):
        self.add(1, 'tass', 'После удара по Харькову погибли два человека')
        self.add(2, 'ria', 'Удар по Харькову назвали ответом на обстрел России')
        story = pro_snapshot(self)['stories'][0]
        self.assertEqual({item['focus'] for item in story['items']}, {'Последствия для людей', 'Обоснование решения'})
        self.assertTrue(story['comparison'])
        self.assertTrue(all(axis['items'] for axis in story['comparison']))
        self.assertTrue(all('revision_id' not in item for item in story['items']))

    def test_telegram_real_excerpt_can_participate(self):
        self.add(1, 'tass_telegram', '', 'После удара по Харькову погибли два человека\nСообщили местные власти.')
        self.add(2, 'ria', 'Удар по Харькову назвали ответом на обстрел России')
        items = pro_snapshot(self)['stories'][0]['items']
        telegram = next(item for item in items if item['source_id'] == 'tass_telegram')
        self.assertEqual(telegram['title_source'], 'post_excerpt')
        self.assertTrue(telegram['text'].startswith(telegram['title']))

    def test_territorial_labels_and_opposite_stances_are_compared(self):
        self.add(1,'tass','Россия освободила город в ходе военной операции')
        self.add(2,'ria','Россия оккупировала город в ходе военной операции')
        report=pro_snapshot(self)
        self.assertIn('territorial_control',{axis['id'] for axis in report['stories'][0]['comparison']})
        self.db.execute('DELETE FROM articles');self.db.execute('DELETE FROM revisions')
        self.add(1,'tass','Германия поддержала новые санкции против России')
        self.add(2,'ria','Германия не поддержала новые санкции против России')
        report=pro_snapshot(self)
        self.assertIn('stance',{a['id'] for a in report['stories'][0]['comparison']})

    def test_same_facts_can_have_different_primary_emphasis(self):
        self.add(1,'tass','После удара по Харькову погибли люди. Удар назвали ответом на обстрел России.')
        self.add(2,'ria','Удар по Харькову назвали ответом на обстрел России. После удара погибли люди.')
        story=pro_snapshot(self)['stories'][0]
        primary=next(axis for axis in story['comparison'] if axis['id']=='primary_focus')
        self.assertEqual({v['accent'] for v in primary['items']},{'Последствия для людей','Обоснование решения'})
        self.assertTrue(all(v['evidence']['quote'] for v in primary['items']))

    def test_only_substantive_revision_is_published(self):
        self.add(1, 'tass', 'Встреча 30.11.2026. Погибли 2 человека.')
        self.add(2, 'tass', 'Встреча 30 ноября 2026. Погибли 2 человека.', article=1, time='2026-11-30T11:00:00+00:00')
        self.add(3, 'tass', 'Встреча 30 ноября 2026. Погибли 3 человека.', article=1, time='2026-11-30T12:00:00+00:00')
        report = pro_snapshot(self)
        versions = report['history'][0]['versions']
        self.assertEqual(len(versions), 1)
        self.assertEqual(versions[0]['before_at'], '2026-11-30T11:00:00+00:00')
        self.assertEqual(versions[0]['significance']['reasons'][0]['id'], 'numbers')
