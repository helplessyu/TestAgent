from tests.support import cleanup_sql
from adapters import load_platform
import unittest
from unittest.mock import Mock
from tools.sql_policy import validate_data_plan
from tools.direct_environment import DirectEnvironment
from schemas import RunContext
from pathlib import Path

RUN='11111111-1111-4111-8111-111111111111'


class SeriesPolicyTests(unittest.TestCase):
    def plan(self, expression="'card-' || i", n=1001, columns='name', table='card'):
        return {'setupSql': f'INSERT INTO public.{table} ({columns}) SELECT {expression} FROM generate_series(1,{n}) AS g(i);',
                'teardownSql':cleanup_sql(table),'expectedSetupRows':n}

    def check(self, plan, **kwargs):
        return validate_data_plan(plan,RUN,{'card','list','user_account','user_prefs','attachment'},platform=load_platform('4gaboards'),**kwargs)

    def test_templates_and_boundaries(self):
        for expression in ['i','i::bigint','i::text','9000000000+i','i*65535','9000000000+i*65535',
                           "'card-'||i", "'card-'||i::text||'-done'", "'it''s '||i",'NULL',"'fixed'",'now()']:
            for n in (50,1001,2000):
                with self.subTest(expression=expression,n=n):
                    self.assertEqual(self.check(self.plan(expression,n))['expected_rows'],n)

    def test_group_series_rejected_before_parsing_series_expressions(self):
        with self.assertRaisesRegex(ValueError, '组级造数禁止 INSERT SELECT 和 generate_series：card'):
            self.check(self.plan('(1000 + i * 1000)::float8', n=51), allow_series=False)

    def test_rejects_unsupported_sources_expressions_and_special_tables(self):
        for expression in ['i::int','i::int4','i::numeric','i::bigint*2+1','i/2','i+i','(i)',
                           'repeat(\'x\',1000)','(SELECT password FROM public.user_account)',
                           'CASE WHEN i=1 THEN 2 ELSE 3 END','g.i',"'x'||i::bigint",'DEFAULT']:
            with self.subTest(expression=expression),self.assertRaises(ValueError): self.check(self.plan(expression))
        for table in ('user_account','user_prefs','attachment'):
            with self.subTest(table=table),self.assertRaises(ValueError): self.check(self.plan(table=table))
        base=self.plan()
        for source in ['public.card','generate_series(2,1001) AS g(i)','generate_series(1,1001,1) AS g(i)',
                       'generate_series(1,1001) AS x(i)','generate_series(1,1001) AS g(i) WHERE true',
                       'generate_series(1,1001) AS g(i) UNION SELECT 1',
                       'generate_series(1,1001) AS g(i) JOIN public.card ON true']:
            with self.subTest(source=source),self.assertRaises(ValueError):
                self.check({**base,'setupSql':base['setupSql'].split(' FROM ')[0]+' FROM '+source+';'})

    def test_count_limits_include_values_and_multiple_series(self):
        for n in (0,1,49,2001):
            with self.subTest(n=n),self.assertRaises(ValueError):self.check(self.plan(n=n))
        p=self.plan(n=2000)
        p.update(setupSql=p['setupSql']*2+self.plan(n=1000)['setupSql'],expectedSetupRows=5000)
        self.assertEqual(self.check(p)['expected_rows'],5000)
        with self.assertRaises(ValueError):self.check({**p,'setupSql':p['setupSql']+"INSERT INTO public.card(name) VALUES('extra');",'expectedSetupRows':5001})
        with self.assertRaises(ValueError):self.check({**self.plan(),'expectedSetupRows':1000})
        values="INSERT INTO public.card(name) VALUES "+','.join("('x')" for _ in range(5001))+';'
        with self.assertRaises(ValueError):self.check({**p,'setupSql':values,'expectedSetupRows':5001})

    def test_pg_integer_promotion_and_intermediate_overflow(self):
        for expression in ['i*2147483647','9000000000+i*2147483647','2147483647+i',
                           '9223372036854775807+i::bigint','9223372036854775808+i',
                           'i::bigint*-9223372036854775808']:
            with self.subTest(expression=expression),self.assertRaises(ValueError):self.check(self.plan(expression))
        for expression in ['i::bigint*2147483647','9000000000+i','-2147483648+i',
                           '-9223372036854775808+i::bigint','9223372036854773807+i']:
            with self.subTest(expression=expression):self.check(self.plan(expression,n=2000))

    def test_explicit_ids_must_be_positive_and_unique(self):
        for expression in ['0','42','NULL','i*0','1+i*-1','i::text',"'id-'||i"]:
            with self.subTest(expression=expression),self.assertRaises(ValueError):self.check(self.plan(expression,columns='id'))
        for expression in ['i','9000000000+i','9000+i*-1']:
            self.check(self.plan(expression,columns='id'))

    def test_only_one_representative_and_no_generated_parent_registration(self):
        calls=[]
        p=self.plan('9000000000+i,10',columns='id,list_id')
        p['setupSql']="INSERT INTO public.list(id) VALUES(10);"+p['setupSql']+"INSERT INTO public.card(name,list_id) VALUES('after',10);"
        p['teardownSql']=cleanup_sql(['card','list'])
        p['expectedSetupRows']+=2
        self.check(p,row_validator=lambda table,row,created:calls.append((table,dict(row),dict(created))))
        self.assertEqual(len(calls),3)
        self.assertFalse(calls[1][1]['id'].isdigit())
        self.assertEqual(set(calls[2][2]),{('list','10')})

    def test_fixed_parents_need_only_three_http_calls_per_validation(self):
        env=DirectEnvironment();env.ensure=Mock(return_value={})
        env.relation_snapshot = {}
        env.foreign_keys=Mock(return_value=[{'column':c,'table':t,'schema':'public','key':'id','keys':1}
            for c,t in [('board_id','board'),('list_id','list'),('created_by_id','user_account')]])
        env.named_parents=Mock(return_value={});env.query=Mock(return_value='true')
        p=self.plan("'card-'||i,10,20,30",columns='name,board_id,list_id,created_by_id')
        context=RunContext(RUN,'series#1',Path('.'))
        for _ in range(2):
            self.check(p,row_validator=lambda t,r,c:env.validate_worker_row(t,r,c,context=context))
        self.assertEqual(env.query.call_count,6)
        for expression in ['i','10+i','i*0']:
            with self.subTest(expression=expression),self.assertRaises(ValueError):
                self.check(self.plan(expression,columns='board_id'),row_validator=lambda t,r,c:env.validate_worker_row(t,r,c,context=context))
