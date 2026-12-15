"""Crawl the application response graph without relying on the historical link import."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree

import directory
from test_workflows import Client


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.anchors = set()
        self.ids = set()
        self.canonical = []
        self.images = []
        self.headings = 0
        self.descriptions = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if 'id' in fields:
            self.ids.add(fields['id'])
        if tag == 'a' and 'href' in fields:
            self.anchors.add(fields['href'])
        if tag == 'link' and fields.get('rel') == 'canonical':
            self.canonical.append(fields['href'])
        if tag == 'img':
            self.images.append(fields)
        if tag == 'h1':
            self.headings += 1
        if tag == 'meta' and fields.get('name') == 'description':
            self.descriptions.append(fields.get('content'))


class ReleaseCrawl(unittest.TestCase):
    def test_rendered_graph(self):
        host = 'https://release.example.org'
        with tempfile.TemporaryDirectory() as tmp, patch.object(directory, 'DB', Path(tmp)/'release.db'), patch.dict(
            os.environ, PFT_ORIGIN=host, PFT_PUBLIC='1', PFT_SUPPORT='desk@example.org',
            PFT_OPERATOR='Release fixture', PFT_GUIDES='approved', PFT_REVIEWED_OILS=''
        ):
            directory.seed()
            client = Client(self)
            entries = ElementTree.fromstring(client.call('/sitemap.xml'))
            routes = {urlsplit(entry[0].text).path for entry in entries}
            self.assertEqual(len(routes), len(entries))
            self.assertTrue({'/', '/oils/amber', '/data', '/guides/what-is-ifra'} <= routes)
            self.assertTrue(routes.isdisjoint({'/audit.html', '/drafts', '/pricing', '/account', '/admin', '/shop'}))
            descriptions = {}
            paths = {}
            graph = {}
            fragments = []
            for path in sorted(routes):
                raw = client.call(path).decode()
                self.assertNotIn('X-Robots-Tag', client.headers, path)
                self.assertNotIn('noindex', raw, path)
                doc = Document(raw)
                self.assertEqual(doc.headings, 1, path)
                self.assertEqual(doc.canonical, [host+path], path)
                self.assertEqual(len(doc.descriptions), 1, path)
                description = doc.descriptions[0]
                self.assertTrue(description, path)
                self.assertNotIn(description, descriptions, path)
                descriptions[description] = path
                self.assertIn('og:description', raw)
                graph_json = json.loads(re.search(r'application/ld\+json">(.*?)</script>', raw)[1])
                self.assertIn(host+path+'#page', {v['@id'] for v in graph_json['@graph']})
                for image in doc.images:
                    self.assertTrue({'width','height','alt'} <= image.keys(), path)
                paths[path] = doc.ids
                graph[path] = set()
                for href in doc.anchors:
                    u = urlsplit(href)
                    if u.netloc or u.scheme:
                        continue
                    target = u.path or path
                    if u.fragment:
                        fragments.append((path,target,u.fragment))
                    if target in routes and not u.query:
                        graph[path].add(target)
            for source,target,fragment in fragments:
                if target in routes:
                    self.assertIn(fragment, paths[target], (source,target))
            reached = {'/'}
            depth = 0
            while True:
                expanded = reached.union(*(graph[path] for path in reached))
                if reached == expanded:
                    break
                depth += 1
                reached = expanded
            self.assertEqual(routes-reached, set())
            print('Release fixture:',len(routes),'canonical pages,',sum(map(len,graph.values())),
                  'internal pairs, maximum depth',depth)
