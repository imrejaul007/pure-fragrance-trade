"""Exercise registration and recovery over STARTTLS without external delivery."""
from concurrent.futures import ThreadPoolExecutor
from email import policy
from email.parser import BytesParser
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit,parse_qs

import directory
import trade
from test_workflows import Client


def receive(listener,context):
    def send(line):
        conn.sendall(line+b'\r\n')
    def expect(command):
        line=reader.readline(8192)
        if not line.upper().startswith(command):
            raise ValueError('Unexpected command, expected '+command.decode())
    conn,_=listener.accept()
    with conn:
        conn.settimeout(5)
        send(b'220 localhost fixture')
        with conn.makefile('rb') as reader:
            expect(b'EHLO ')
            send(b'250-localhost')
            send(b'250 STARTTLS')
            expect(b'STARTTLS')
            send(b'220 proceed')
        with context.wrap_socket(conn,server_side=True) as conn,conn.makefile('rb') as reader:
            expect(b'EHLO ')
            send(b'250 localhost')
            expect(b'MAIL FROM:<DESK@EXAMPLE.ORG>')
            send(b'250 sender')
            expect(b'RCPT TO:<BUYER@EXAMPLE.ORG>')
            send(b'250 recipient')
            expect(b'DATA')
            send(b'354 go')
            body=[]
            while True:
                line=reader.readline(8192)
                if line==b'.\r\n':break
                if not line or len(body)>100:raise ValueError('Invalid mail data')
                body.append(line)
            send(b'250 accepted')
            expect(b'QUIT')
            send(b'221 bye')
            return BytesParser(policy=policy.default).parsebytes(b''.join(body))


@unittest.skipUnless(shutil.which('openssl'),'Requires OpenSSL command line')
class MailTransport(unittest.TestCase):
    def test_tls_verification_and_recovery(self):
        folder=Path(self.enterContext(TemporaryDirectory()))
        cert,key=folder/'cert.pem',folder/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
            '-keyout',str(key),'-out',str(cert)],check=True,capture_output=True,timeout=20)
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert,key)
        listener=self.enterContext(socket.socket())
        listener.bind(('127.0.0.1',0))
        listener.settimeout(6)
        listener.listen()
        self.enterContext(patch.dict(os.environ,SSL_CERT_FILE=str(cert),
            PFT_SMTP_HOST='127.0.0.1',PFT_SMTP_PORT=str(listener.getsockname()[1]),
            PFT_SMTP_USER='',PFT_SMTP_PASSWORD='',PFT_SENDER='desk@example.org',PFT_ORIGIN='https://example.org'))
        self.enterContext(patch.object(directory,'DB',folder/'cat.db'))
        directory.seed()
        db=trade.connect(directory.DB)
        self.addCleanup(db.close)
        client=Client(self)
        address='buyer@example.org'
        def deliver(path,purpose):
            with ThreadPoolExecutor(max_workers=1) as worker:
                inbound=worker.submit(receive,listener,context)
                trade.flush(db)
                msg=inbound.result(timeout=12)
            self.assertEqual(msg['To'],address)
            link=urlsplit(msg.get_content().strip().splitlines()[-1])
            self.assertEqual((link.scheme,link.netloc,link.path),('https','example.org',path))
            query=parse_qs(link.query)
            self.assertEqual(query['type'],[purpose])
            row=db.execute('SELECT state,body FROM outbox ORDER BY id DESC LIMIT 1').fetchone()
            self.assertEqual(tuple(row),('sent',''))
            with db:trade.receipt(db,str(msg['Message-ID']),'delivered')
            return query['code'][0]
        password=trade.token()
        client.post('/register','register',email=address,password=password,consent='yes')
        code=deliver('/confirm','verify')
        client.post('/confirm','confirm',purpose='verify',code=code)
        client.post('/sign-in','login',303,email=address,password=password)
        client.post('/recover','recover',email=address)
        new=trade.token()
        client.post('/recover','reset',303,code=deliver('/recover','recover'),password=new)
        client.call('/account',303)
        client.post('/sign-in','login',303,email=address,password=new)
        self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE state='delivered'").fetchone()[0],2)
