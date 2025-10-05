# -*- coding: utf-8 -*-
# -------------------------------------------------------------------------------
# Name:         sfp_bevigil
# Purpose:      Query BeVigil API for OSINT data.
#
# Author:      Jules <jules@spiderfoot.net>
#
# Created:     2024-07-15
# Copyright:   (c) Jules
# Licence:     MIT
# -------------------------------------------------------------------------------

import json

from spiderfoot import SpiderFootEvent, SpiderFootPlugin


class sfp_bevigil(SpiderFootPlugin):

    meta = {
        'name': "BeVigil",
        'summary': "Find domains, subdomains, URLs, and S3 buckets from mobile apps.",
        'flags': ["apikey"],
        'useCases': ["Footprint", "Investigate", "Passive"],
        'categories': ["Mobile App Analysis"],
        'dataSource': {
            'website': "https://bevigil.com/",
            'model': "FREE_AUTH_LIMITED",
            'references': [
                "https://osint.bevigil.com/",
                "https://github.com/Bevigil/BeVigil-OSINT-CLI"
            ],
            'apiKeyInstructions': [
                "Visit https://bevigil.com/osint-api",
                "Click on 'Login for free API Key'",
                "Register a new account or sign in",
                "The API key is available in your profile"
            ],
            'favIcon': "https://bevigil.com/favicon.ico",
            'logo': "https://bevigil.com/_next/image?url=https%3A%2F%2Fd1xbgwjg7a97qz.cloudfront.net%2Fbevigil-assets%2Fimages%2Flogo%2Flogo-nav-light.svg&w=256&q=75",
            'description': "BeVigil is a security search engine for mobile apps. "
            "It allows you to find domains, subdomains, URLs, and S3 buckets from mobile apps."
        }
    }

    opts = {
        'api_key': '',
        'fetch_subdomains': True,
        'fetch_urls': True,
        'fetch_s3_buckets': True,
    }

    optdescs = {
        'api_key': "BeVigil API Key.",
        'fetch_subdomains': "Fetch subdomains associated with the domain.",
        'fetch_urls': "Fetch URLs associated with the domain.",
        'fetch_s3_buckets': "Fetch S3 buckets associated with the domain.",
    }

    results = None
    errorState = False

    def setup(self, sfc, userOpts=dict()):
        self.sf = sfc
        self.results = self.tempStorage()
        self.__dataSource__ = "BeVigil"

        for opt in list(userOpts.keys()):
            self.opts[opt] = userOpts[opt]

    def watchedEvents(self):
        return ["DOMAIN_NAME"]

    def producedEvents(self):
        return [
            "SUB_DOMAIN",
            "URL",
            "AMAZON_S3_BUCKET",
        ]

    def handleEvent(self, event):
        eventName = event.eventType
        eventData = event.data

        if self.errorState:
            return

        if self.opts['api_key'] == "":
            self.error("You need to supply an API key for BeVigil")
            self.errorState = True
            return

        if eventData in self.results:
            self.debug(f"Skipping {eventData}, already checked.")
            return

        self.results[eventData] = True

        if eventName == 'DOMAIN_NAME':
            if self.opts['fetch_subdomains']:
                self.query_subdomains(eventData, event)
            if self.opts['fetch_urls']:
                self.query_urls(eventData, event)
            if self.opts['fetch_s3_buckets']:
                self.query_s3_buckets(eventData, event)

    def query_subdomains(self, qry, event):
        headers = {'X-API-KEY': self.opts['api_key']}
        res = self.sf.fetchUrl(
            f"https://osint.bevigil.com/api/{qry}/subdomains/",
            headers=headers,
            timeout=self.opts['_fetchtimeout'],
            useragent=self.opts['_useragent']
        )

        if res['code'] != '200':
            self.error(f"Unable to fetch subdomains for {qry}")
            return

        try:
            data = json.loads(res['content'])
            for subdomain in data.get('subdomains', []):
                evt = SpiderFootEvent("SUB_DOMAIN", subdomain, self.__name__, event)
                self.notifyListeners(evt)
        except Exception as e:
            self.error(f"Error processing response from BeVigil: {e}")


    def query_urls(self, qry, event):
        headers = {'X-API-KEY': self.opts['api_key']}
        res = self.sf.fetchUrl(
            f"https://osint.bevigil.com/api/{qry}/urls/",
            headers=headers,
            timeout=self.opts['_fetchtimeout'],
            useragent=self.opts['_useragent']
        )

        if res['code'] != '200':
            self.error(f"Unable to fetch URLs for {qry}")
            return

        try:
            data = json.loads(res['content'])
            for url in data.get('urls', []):
                evt = SpiderFootEvent("URL", url, self.__name__, event)
                self.notifyListeners(evt)
        except Exception as e:
            self.error(f"Error processing response from BeVigil: {e}")

    def query_s3_buckets(self, qry, event):
        headers = {'X-API-KEY': self.opts['api_key']}
        res = self.sf.fetchUrl(
            f"https://osint.bevigil.com/api/{qry}/s3/",
            headers=headers,
            timeout=self.opts['_fetchtimeout'],
            useragent=self.opts['_useragent']
        )

        if res['code'] != '200':
            self.error(f"Unable to fetch S3 buckets for {qry}")
            return

        try:
            data = json.loads(res['content'])
            for bucket in data.get('s3_buckets', []):
                evt = SpiderFootEvent("AMAZON_S3_BUCKET", bucket, self.__name__, event)
                self.notifyListeners(evt)
        except Exception as e:
            self.error(f"Error processing response from BeVigil: {e}")