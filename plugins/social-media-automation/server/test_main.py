"""Offline tests use generated local fixtures and an isolated data directory."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import main


class QueueTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.asset = self.folder / 'clip.mp4'
        self.asset.write_bytes(b'test fixture')
        self.home = self.folder / 'state'
        env = patch.dict(os.environ, SOCIAL_MEDIA_HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.args = dict(platform='youtube', account='@Local', caption='First draft',
                         media_path=str(self.asset), publish_at='2001-02-03T12:00',
                         timezone='+02:00', rights_reference='Local test fixture')

    def draft(self, **changes):
        return main.run('schedule_post', {**self.args, **changes})

    def approve(self, post):
        return main.run('review_post', dict(post_id=post['post_id'], decision='approve'))

    def test_dashboard_and_preflight(self):
        args = dict(platform='instagram', account='demo', caption='<script>bad()</script> שלום',
                    media_path=str(self.asset), publish_at='2035-03-02T10:00', timezone='UTC', rights_reference='owned')
        key = main.run('schedule_post', args)['post_id']
        with self.assertRaises(ValueError):
            main.run('check_delivery', dict(post_id=key))
        main.run('review_post', dict(post_id=key, decision='approve'))
        self.assertEqual(main.run('check_delivery', dict(post_id=key))['post_id'], key)
        html = Path(main.run('export_dashboard', {})['html_path']).read_text(encoding='utf8')
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)
        self.assertIn('שלום', html)
        self.asset.write_bytes(b'new')
        with self.assertRaises(ValueError):
            main.run('check_delivery', dict(post_id=key))

    def test_workflow(self):
        pending = self.draft()
        self.assertEqual(pending['publish_at_utc'], '2001-02-03T10:00:00Z')
        self.assertEqual(pending['status'], 'pending')
        key = pending['post_id']
        self.assertEqual(main.run('due_posts', {})['posts'], [])
        schedule = dict(post_id=key, provider='Buffer', remote_id='demo-42')
        receipt = dict(post_id=key, receipt_url='https://youtu.be/fixture')
        with self.assertRaises(ValueError):
            main.run('record_scheduled', schedule)
        with self.assertRaises(ValueError):
            main.run('record_publication', receipt)
        self.approve(pending)
        self.assertEqual(main.run('due_posts', {})['posts'][0]['post_id'], key)
        scheduled = main.run('record_scheduled', schedule)
        self.assertEqual(scheduled['status'], 'scheduled')
        self.assertEqual(scheduled['remote_id'], 'demo-42')
        with self.assertRaises(ValueError):
            main.run('record_scheduled', schedule)
        self.assertFalse(main.run('due_posts', {})['posts'])
        other = self.approve(self.draft(account='Other'))
        with self.assertRaises(ValueError):
            main.run('record_scheduled', dict(schedule, post_id=other['post_id'], provider='buffer'))
        published = main.run('record_publication', receipt)
        self.assertEqual(published['status'], 'published')
        self.assertEqual(main.run('list_posts', dict(status='published'))['posts'], [published])
        with self.assertRaises(ValueError):
            main.run('record_publication', dict(receipt,post_id=other['post_id']))
        with self.assertRaises(ValueError):
            self.approve(published)

    def test_media_check_before_and_after_approval(self):
        pending = self.draft()
        self.asset.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.approve(pending)
        self.asset.write_bytes(b'test fixture')
        self.approve(pending)
        self.asset.write_bytes(b'changed again')
        due = main.run('due_posts', {})
        self.assertFalse(due['posts'])
        self.assertEqual(due['blocked'][0]['post_id'],pending['post_id'])
        with self.assertRaises(ValueError):
            main.run('record_scheduled',dict(post_id=pending['post_id'],provider='provider',remote_id='id'))
        self.asset.unlink()
        self.assertFalse(main.run('due_posts', {})['posts'])

    def test_duplicates_and_rejection(self):
        post = self.draft()
        copy = self.folder / 'copy.mp4'
        copy.write_bytes(self.asset.read_bytes())
        with self.assertRaises(ValueError):
            self.draft(media_path=str(copy),account='loCAL',caption='fIRST  draft')
        main.run('review_post',dict(post_id=post['post_id'],decision='reject'))
        new = self.draft()
        self.assertNotEqual(new['post_id'],post['post_id'])
        self.assertEqual(self.draft(platform='x')['status'],'pending')

    def test_calendar_and_future_date(self):
        self.approve(self.draft(caption='=formula',publish_at='2100-01-01T00:00'))
        self.assertEqual(main.run('due_posts',{})['posts'],[])
        out = main.run('export_calendar',{})
        self.assertEqual(out['rows'],1)
        with Path(out['csv_path']).open(encoding='utf-8-sig',newline='') as f:
            item = next(csv.DictReader(f))
        self.assertEqual(item['caption'],"'=formula")
        self.assertEqual(item['account'],"'@Local")
        self.assertEqual(item['publish_at_utc'],'2099-12-31T22:00:00Z')

    def test_receipt_guard(self):
        post=self.approve(self.draft())
        for url in ('https://youtube.com.bad.invalid/fake','https://example@youtube.com/watch','http://youtu.be/no','https://instagram.com/demo'):
            with self.assertRaises(ValueError):
                main.run('record_publication',dict(post_id=post['post_id'],receipt_url=url))
        ok=main.run('record_publication',dict(post_id=post['post_id'],receipt_url='https://www.youtube.com/watch?v=demo'))
        self.assertEqual(ok['status'],'published')

    def test_handoff(self):
        manifest=self.folder/'handoff.json'
        args=dict(self.args,manifest_path=str(manifest))
        del args['media_path'],args['caption']
        data=dict(target='social-media-automation',status='draft',caption='Imported',
                  path=self.asset.name,sha256=hashlib.sha256(self.asset.read_bytes()).hexdigest(),
                  media=dict(width=1080,height=1920,codec='h264'))
        for change in [dict(path='../clip.mp4'),dict(path='..' + chr(92) + 'clip.mp4'),
                       dict(path=str(self.asset)),dict(sha256='0'*64),dict(target='other'),
                       dict(status='approved'),dict(caption='')]:
            manifest.write_text(json.dumps({**data,**change}))
            with self.assertRaises(ValueError):
                main.run('import_handoff',args)
        manifest.write_text(json.dumps(data))
        draft=main.run('import_handoff',args)
        self.assertEqual(draft['status'],'pending')
        self.assertEqual(draft['caption'],'Imported')
        self.assertEqual(main.run('import_handoff',dict(args,caption='Override'))['caption'],'Override')
        with self.assertRaises(ValueError):
            self.draft(caption='Imported')

    def test_timezone(self):
        self.assertEqual(main.scheduled('2026-12-30T12:30Z','UTC'),'2026-12-30T12:30:00Z')
        with self.assertRaises(ValueError):
            main.scheduled('2026-12-30T12:30-04:00','+02:00')
        with self.assertRaises(ValueError):
            main.scheduled('2026-12-30T12:30','+14:45')

    def test_bundled_jerusalem(self):
        winter = self.draft(publish_at='2026-01-15T12:00', timezone='Asia/Jerusalem')
        summer = self.draft(caption='Summer', publish_at='2026-07-15T12:00', timezone='Asia/Jerusalem')
        self.assertEqual(winter['publish_at_utc'], '2026-01-15T10:00:00Z')
        self.assertEqual(summer['publish_at_utc'], '2026-07-15T09:00:00Z')
        with self.assertRaises(ValueError):
            self.draft(caption='Invalid', timezone='Invalid/Zone')

    def test_dst(self):
        for s in ('2026-03-08T02:30','2026-11-01T01:30'):
            with self.assertRaises(ValueError):
                main.scheduled(s,'America/New_York')
        self.assertEqual(main.scheduled('2026-11-01T01:30-05:00','America/New_York'),'2026-11-01T06:30:00Z')

    def test_performance(self):
        path=self.folder/'metrics.csv'
        path.write_text('platform,views,likes,comments,shares,post_id\nx,80,2,1,0,a\nx,20,1,0,1,b\ninstagram,0,0,0,0,c\n')
        result=main.run('analyze_performance',dict(csv_path=str(path)))['by_platform']
        self.assertEqual(result['x']['engagement_percent'],5)
        self.assertIsNone(result['instagram']['engagement_percent'])
        path.write_text(path.read_text()+'x,1,1,1,1,a\n')
        with self.assertRaises(ValueError):
            main.analyze(path)

    def test_stdio(self):
        requests=[('initialize',{'protocolVersion':'2025-06-18'}),('ping',{}),('tools/list',{}),
                  ('tools/call',dict(name='schedule_post',arguments=self.args)),
                  ('tools/call',dict(name='schedule_post',arguments=self.args))]
        stream=''.join(json.dumps(dict(jsonrpc='2.0',id=i,method=m,params=p))+'\n' for i,(m,p) in enumerate(requests))
        proc=subprocess.run([sys.executable,'-B',main.__file__],input=stream,text=True,capture_output=True,check=True,timeout=10)
        responses=[json.loads(line)['result'] for line in proc.stdout.splitlines()]
        self.assertEqual(responses[0]['serverInfo']['version'],main.VERSION)
        self.assertEqual(responses[1],{})
        self.assertEqual(len(responses[2]['tools']),11)
        self.assertFalse(responses[3]['isError'])
        self.assertTrue(responses[4]['isError'])


if __name__=='__main__':
    unittest.main()
