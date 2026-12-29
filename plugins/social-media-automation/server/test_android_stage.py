"""No device enumeration, daemon startup or real subprocess calls."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import android_stage as stage
import main


class ManualAndroidTests(unittest.TestCase):
    def setUp(self):
        block = patch('subprocess.run', side_effect=AssertionError('Unexpected external command'))
        block.start()
        self.addCleanup(block.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, SOCIAL_MEDIA_HOME=str(self.root/'data'))
        env.start()
        self.addCleanup(env.stop)
        self.calls = []
        self.device = 'authorized'
        self.file = self.root/'clip.mp4'
        self.file.write_bytes(b'\x00\x00\x00\x18ftypisom' + b'synthetic fixture')
        self.digest = hashlib.sha256(self.file.read_bytes()).hexdigest()
        self.post = main.run('schedule_post', dict(platform='youtube',account='fixture', caption='test',
                            publish_at='2026-01-01T12:00',timezone='UTC',rights_reference='test',
                            media_path=str(self.file)))
        self.opts = ['--enable-devices','stage','--serial','fixture','--post-id',self.post['post_id']]

    def fake(self,*args,**kwargs):
        self.calls.append(args)
        if args[0]=='devices':
            return b'List of devices attached\nfixture device\nother unauthorized\n'
        self.assertEqual(args[:2],('-s','fixture'))
        if args[2]=='push':
            self.assertEqual(Path(args[3]).read_bytes(),self.file.read_bytes())
            self.assertTrue(args[4].startswith('/sdcard/Movies/SocialMedia/'))
        if args[2:4]==('shell','sha256sum'):
            return self.digest.encode()+b'  '+args[-1].encode()
        if args[2:4]==('shell','pm'):
            return b'package:fixture.apk'
        if args[2:4]==('shell','monkey'):
            return b'Events injected: 1'
        if args[2]=='exec-out':
            return b'\x89PNG\r\n\x1a\nfixture'
        return b''

    def invoke(self,args):
        return stage.execute(stage.parse(args),run=self.fake)

    def approve(self):
        main.run('review_post',dict(post_id=self.post['post_id'],decision='approve'))

    def test_no_access_by_default(self):
        for args in (['list'],self.opts[1:],['--enable-devices','screenshot','--serial','fixture'],
                     ['--enable-devices','open','--serial','bad;serial','--platform','x']):
            with self.assertRaises(ValueError):
                self.invoke(args)
        self.assertEqual(self.calls,[])

    def test_requires_approval_and_unchanged_file(self):
        with self.assertRaises(ValueError):
            self.invoke(self.opts)
        self.approve()
        self.file.write_bytes(self.file.read_bytes()+b'changed')
        with self.assertRaises(ValueError):
            self.invoke(self.opts)
        self.assertEqual(self.calls,[])

    def test_transfer_hash_and_unchanged_status(self):
        self.approve()
        response=self.invoke(self.opts)
        self.assertEqual(response['sha256'],self.digest)
        self.assertFalse(response['published'])
        self.assertEqual(main.run('list_posts',{})['posts'][0]['status'],'approved')
        self.digest='0'*64
        with self.assertRaises(ValueError):
            self.invoke(self.opts)

    def test_unauthorized(self):
        self.approve()
        self.opts[3]='other'
        with self.assertRaises(ValueError):
            self.invoke(self.opts)
        self.assertEqual(self.calls,[('devices','-l')])

    def test_manual_operations(self):
        devices=self.invoke(['--enable-devices','list'])['devices']
        self.assertEqual(len(devices),2)
        result=self.invoke(['--enable-devices','open','--serial','fixture','--platform','youtube'])
        self.assertTrue(result['launch_requested'])
        self.assertIn('com.google.android.youtube',self.calls[-1])
        shot=self.invoke(['--enable-devices','screenshot','--serial','fixture','--allow-screenshot'])
        self.assertTrue(Path(shot['screenshot_path']).is_file())


if __name__=='__main__':
    unittest.main()
