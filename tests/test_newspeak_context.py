"""Contextual vocabulary, literal counterexamples and paired headline evidence.

Constructed development cases, not an independent accuracy benchmark.
"""
import json
import unittest
from media_strazh.analysis import analyze,VERSION
from media_strazh.rating import publication_types
from media_strazh.meaning import framing_profile,substantive_revision
from media_strazh.newspeak import clarification_delta,follow_up_observation

ECONOMY=(
 'В России назрела необходимость налоговой донастройки.',
 'Правительство объявило донастройку налоговой системы.',
 'Индексации выплат не будет из-за бюджетной сдержанности региона.',
 'Компания объяснила паузу в инвестициях инвестиционной сдержанностью.',
 'В угольной отрасли происходит управляемое сжатие.',
 'В магазинах возможны корректировки ассортимента за счёт изменения поставок.',
 'В России ожидается компактный урожай зерна.',
)
HEADLINES=(
 ('clickbait.withheld_reaction','В Кремле отреагировали на решение суда.','В Кремле назвали решение незаконным.'),
 ('clickbait.withheld_item','Режиссёр рассказал о «Севере» и ещё одном проекте','Режиссёр назвал проекты «Север» и «Юг».'),
 ('clickbait.withheld_method','Врач раскрыл один способ улучшить сон','Врач посоветовал проветривать комнату перед сном.'),
)


def hits(text,rule,title=''):
    return [f for f in analyze({'title':title,'text':text})['findings'] if f['rule_id']==rule]


class NewspeakContextTests(unittest.TestCase):
    def test_economic_expressions_are_review_candidates_with_original_spans(self):
        for original in ECONOMY:
            for field in ('text','title'):
                document={'text':'Опубликованы подробности.',field:'🧩 '+original}
                with self.subTest(field=field,text=original):
                    result=analyze(document)
                    found=[f for f in result['findings'] if f['rule_id']=='newspeak.economic_adjustment']
                    self.assertTrue(found,result)
                    for f in found:
                        self.assertEqual(f['rating_weight'],1)
                        self.assertTrue(f['explanation'] and f['review_question'])
                        for e in f['evidence']:
                            self.assertEqual(document[e['field']][e['start']:e['end']],e['quote'])
                    self.assertEqual(result['algorithm_version'],VERSION)
                    json.dumps(result,ensure_ascii=False)

    def test_context_does_not_spread_from_unrelated_political_paragraph(self):
        cases=(
          'Правительство обсудило бюджет.\n\nАрхиватор выполняет управляемое сжатие изображений.',
          'В цилиндре двигателя происходит управляемое сжатие газа.',
          'На подоконнике получился компактный урожай помидоров.',
          'Учебник объясняет управляемое сжатие газа в цилиндре.',
          'Россию обсуждали в новостях. Компактный урожайный сорт подходит для балкона.',
        )
        for text in cases:self.assertFalse(hits(text,'newspeak.economic_adjustment'),text)

    def test_compensation_requires_penalty_context(self):
        self.assertTrue(hits('За нарушение предусмотрена корректировка вознаграждения.','newspeak.compensation_adjustment'))
        self.assertFalse(hits('Корректировка вознаграждения связана с ежегодной индексацией.','newspeak.compensation_adjustment'))

    def test_digital_terms_have_subject_and_literal_exclusions(self):
        for text in (
            'В отношении интернет-ресурса применили меры технологического воздействия.',
            'После роуминга для мобильного интернета действует период охлаждения.',
            'В течение периода охлаждения SMS на сим-карте недоступны.',
        ):self.assertTrue(hits(text,'newspeak.digital_restriction'),text)
        for text in (
            'Покупатель вправе отказаться от страховки в период охлаждения.',
            'После периода охлаждения двигателя проводят технический осмотр.',
            'На сайте страховщика объяснён период охлаждения договора.',
            'Процессору нужен период охлаждения при работе в интернете.',
        ):self.assertFalse(hits(text,'newspeak.digital_restriction'),text)

    def test_event_cause_requires_disruption_and_related_object(self):
        for text in (
            'Ремонт НПЗ проводился в ограниченном режиме из-за неблагоприятных внешних факторов.',
            'Поезд повреждён в результате внешнего вмешательства.',
            'Остановка предприятия связана с известными событиями.',
        ):self.assertTrue(hits(text,'newspeak.opaque_event_cause'),text)
        for text in (
            'Неблагоприятные внешние факторы влияют на настроение.',
            'Внешнее вмешательство в выборы обсудили в парламенте.',
            'Известные события упомянуты в учебнике истории.',
            'НПЗ работает в обычном режиме. Известные события освещаются в прессе.',
            'Поезд не повреждён в результате внешнего вмешательства.',
        ):self.assertFalse(hits(text,'newspeak.opaque_event_cause'),text)

    def test_cause_stated_later_in_complete_input_suppresses_missing_cause(self):
        first='Поезд повреждён в результате внешнего вмешательства.'
        for detail in ('Причиной повреждения поезда стала атака БПЛА.',
                       'Речь идёт об атаке беспилотников.'):
            self.assertFalse(hits(first+' '+detail,'newspeak.opaque_event_cause'),detail)
        long=first+'\n'+('Информация о движении поступает. '*100)+'\nПричиной повреждения поезда стала атака БПЛА.'
        self.assertFalse(hits(long,'newspeak.opaque_event_cause'))
        self.assertTrue(hits(first+' Причиной повреждения поезда не стала атака БПЛА.','newspeak.opaque_event_cause'))
        # A cause for a different object far away does not explain the train.
        unrelated=first+'\n'+('Опубликован календарь мероприятий. '*100)+'\nНПЗ остановлен из-за короткого замыкания.'
        self.assertTrue(hits(unrelated,'newspeak.opaque_event_cause'))

    def test_cause_in_body_explains_vague_headline(self):
        self.assertFalse(hits('Причиной повреждения поезда стала атака БПЛА.','newspeak.opaque_event_cause',
                              'Поезд повреждён из-за внешнего вмешательства'))

    def test_literal_counterexamples_no_longer_get_the_legacy_euphemism(self):
        for rule,text in (
            ('lex.euph.incident','Пилот тренажёра отрабатывал жёсткую посадку при боковом ветре.'),
            ('lex.euph.incident','Произошло задымление: на репетиции проверяли сценическую дымовую машину.'),
            ('lex.euph.economy','В учебнике рассмотрена оптимизация расходов методом линейного программирования.'),
            ('lex.euph.economy','Компания объявила корректировку цен: молоко подешевело со 100 до 90 рублей.'),
            ('lex.euph.economy','Корректировка цен означает, что тарифы снизились на 5%.'),
        ):self.assertFalse(hits(text,rule),text)

    def test_exceptions_are_local_and_do_not_hide_actual_harm_or_increases(self):
        for rule,text in (
            ('lex.euph.incident','В театре произошло задымление из-за пожара; зрителей эвакуировали.'),
            ('lex.euph.incident','После жёсткой посадки самолёта пострадали пассажиры.'),
            ('lex.euph.economy','Корректировка цен: они не снизились.'),
            ('lex.euph.economy','Корректировка цен: хлеб подешевел, но молоко подорожало.'),
            ('lex.euph.economy','В учебнике рассмотрена оптимизация алгоритма.\n\nКомпания объявила оптимизацию штата.'),
        ):self.assertTrue(hits(text,rule),text)

    def test_quotation_negation_discussion_status_are_preserved(self):
        rule='newspeak.economic_adjustment';phrase='налоговая донастройка'
        self.assertEqual(hits('Министр заявил: «Необходима '+phrase+'».',rule)[0]['status'],'quoted_candidate')
        self.assertEqual(hits('Фраза «'+phrase+'» используется в публикации.',rule)[0]['status'],'context_only')
        self.assertEqual(hits('Это не '+phrase+', а повышение налогов.',rule)[0]['status'],'context_only')

    def test_headline_patterns_have_exact_paired_evidence_and_body_is_not_a_headline(self):
        for rule,title,text in HEADLINES:
            with self.subTest(rule=rule):
                document={'title':'⚡ '+title,'text':'🗞 '+text}
                found=[f for f in analyze(document)['findings'] if f['rule_id']==rule]
                self.assertEqual(len(found),1)
                self.assertEqual({e['field'] for e in found[0]['evidence']},{'title','text'})
                self.assertTrue(all(e['context']['headline_content_relation'] for e in found[0]['evidence']))
                for e in found[0]['evidence']:self.assertEqual(document[e['field']][e['start']:e['end']],e['quote'])
                self.assertFalse(hits(title+' '+text,rule))

    def test_plain_verbs_counts_explicit_responses_and_unrelated_body_do_not_trigger(self):
        cases=(
            ('В Кремле отреагировали на решение: назвали его незаконным.','В Кремле назвали решение незаконным.'),
            ('В Кремле не отреагировали на решение суда.','В Кремле назвали решение незаконным.'),
            ('В Кремле отреагировали на решение суда.','Редактор назвал новый фильм интересным.'),
            ('В Кремле отреагировали на решение суда.','В Кремле не назвали свою позицию.'),
            ('В Кремле отреагировали на решение суда.','В Кремле назвали новый фильм интересным.'),
            ('Врач раскрыл один способ улучшить сон — проветривать комнату','Врач посоветовал проветривать комнату.'),
            ('Врач раскрыл один способ улучшить сон','Режиссёр посоветовал использовать освещение.'),
            ('Врач раскрыл один способ улучшить сон','Врач не посоветовал использовать лекарства.'),
            ('Прибыл ещё один самолёт','Ранее рейсы «Север» и «Юг» выполнялись утром.'),
            ('Режиссёр рассказал о «Севере» и ещё одном проекте «Юг»','Режиссёр назвал проекты «Север» и «Юг».'),
            ('Режиссёр рассказал о «Севере» и ещё одном проекте','Музей представил выставку «Юг».'),
        )
        for title,text in cases:
            found=[f for f in analyze({'title':title,'text':text})['findings'] if f['rule_id'].startswith('clickbait.withheld_')]
            self.assertFalse(found,(title,found))

    def test_rating_keeps_existing_one_publication_one_vote_convention(self):
        result=analyze({'text':ECONOMY[0]+' '+ECONOMY[2]})
        found=[f for f in result['findings'] if f['rule_id']=='newspeak.economic_adjustment']
        self.assertEqual(len(found),2)
        self.assertEqual(publication_types(found),['euphemism_dysphemism'])
        self.assertTrue(all(f['rating_weight']==1 for f in found))

    def test_pro_profiles_distinguish_indirect_and_direct_economic_language(self):
        indirect=framing_profile('Правительство России объявило налоговую донастройку')
        direct=framing_profile('Правительство России объявило о повышении налогов')
        self.assertIn('economic_indirect',indirect['signature'])
        self.assertIn('economic_direct',direct['signature'])
        self.assertNotEqual(indirect['focus'],direct['focus'])


class ClarificationTests(unittest.TestCase):
    def row(self,text,time,version='v1'):
        return {'text':text,'retrieved_at':time,'extractor_version':version}

    def test_new_cause_after_promise_is_a_substantive_revision(self):
        before='Обстоятельства происшествия уточняются.'
        after='Причина пожара — короткое замыкание в проводке.'
        result=substantive_revision(before,after)
        self.assertIn('clarification',{r['id'] for r in result['significance']['reasons']})
        self.assertEqual(''.join(p['text'] for p in result['before']),before)
        self.assertEqual(''.join(p['text'] for p in result['after']),after)

    def test_a_promise_rephrase_or_unknown_cause_is_not_a_fulfilled_update(self):
        for after in ('Информация будет дополнена.','Причина: пока неизвестна.','Причина происшествия будет установлена позже.','Причина: устанавливается.','Причина: нет информации.','Причина: не сообщается.'):
            self.assertIsNone(clarification_delta('Обстоятельства уточняются.',after),after)

    def test_existing_detail_is_not_mistaken_for_a_new_detail(self):
        before='Причина пожара — замыкание. Обстоятельства уточняются.'
        after='Причина пожара — замыкание. Обстоятельства уточняются. Обновлена пунктуация.'
        self.assertIsNone(clarification_delta(before,after))

    def test_equivalent_detail_formatting_is_not_a_new_clarification(self):
        cases=(('Причина пожара: замыкание проводки.','Причина пожара — замыкание проводки.'),
               ('Погибли два человека.','Погибли 2 человека.'),
               ('Пострадавших нет.','Пострадали 0 человек.'))
        for before,after in cases:
            first='Обстоятельства уточняются. '+before
            last='Обстоятельства уточняются. '+after
            self.assertIsNone(clarification_delta(first,last),(first,last))
        self.assertIsNone(substantive_revision('Обстоятельства уточняются. Погибли два человека.','Обстоятельства уточняются. Погибли 2 человека.'))

    def test_one_snapshot_and_extractor_change_do_not_create_follow_up(self):
        first=self.row('Обстоятельства уточняются.','2026-12-01T10:00:00+00:00')
        self.assertIsNone(follow_up_observation([first]))
        self.assertIsNone(follow_up_observation([first,self.row('Причина: замыкание.','2026-12-01T11:00:00+00:00','v2')]))

    def test_intermediate_clarification_is_not_lost_when_later_removed(self):
        first=self.row('Обстоятельства происшествия уточняются.','2026-12-01T10:00:00+00:00')
        middle=self.row('Причина пожара — замыкание проводки.','2026-12-01T10:10:00+00:00')
        current=self.row('Обстоятельства происшествия уточняются.','2026-12-01T11:00:00+00:00')
        observation=follow_up_observation([first,middle,current])
        self.assertEqual(observation['status'],'details_added')
        self.assertEqual(observation['observed_at'],middle['retrieved_at'])

    def test_follow_up_is_limited_to_saved_versions_and_real_timestamps(self):
        first=self.row('Обстоятельства происшествия уточняются.','2026-12-01T10:00:00+00:00')
        resolved=follow_up_observation([first,self.row('Причина пожара — замыкание проводки.','2026-12-01T10:10:00+00:00')])
        self.assertEqual(resolved['status'],'details_added')
        self.assertFalse(resolved['truth_checked']);self.assertTrue(resolved['saved_versions_only'])
        self.assertIn('замыкание',resolved['detail_quote'])
        pending=follow_up_observation([first,self.row('Обстоятельства происшествия уточняются. Число рейсов выросло с 2 до 3.','2026-12-01T11:00:00+00:00')])
        self.assertEqual(pending['status'],'not_observed')
        self.assertEqual(pending['first_at'],first['retrieved_at'])
        self.assertIsNone(follow_up_observation([first,self.row(first['text'],'2026-12-01T10:05:00+00:00')]))
