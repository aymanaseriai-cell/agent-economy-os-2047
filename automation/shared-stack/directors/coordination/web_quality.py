"""Dependency-free static HTML quality check; no browser, network or shell."""
from html.parser import HTMLParser
import json
import argparse
from pathlib import Path

class Audit(HTMLParser):
    def __init__(self):
        super().__init__(); self.title_depth=0; self.title_count=0; self.title=[]; self.h1=0; self.desc=[]; self.canonical=[]; self.images=0; self.missing_alt=0
    def handle_starttag(self, tag, attrs):
        a={k: v or '' for k,v in attrs}
        if tag=='title': self.title_depth+=1; self.title_count+=1
        elif tag=='h1': self.h1+=1
        elif tag=='meta' and a.get('name','').lower()=='description': self.desc.append(a.get('content','').strip())
        elif tag=='link' and 'canonical' in a.get('rel','').lower().split(): self.canonical.append(a.get('href','').strip())
        elif tag=='img':
            self.images+=1; self.missing_alt+=int('alt' not in a)
    def handle_endtag(self,tag):
        if tag=='title': self.title_depth=max(0,self.title_depth-1)
    def handle_data(self,data):
        if self.title_depth: self.title.append(data)

def audit(html):
    if not isinstance(html,str) or len(html)>2_000_000: raise ValueError('expected HTML text up to 2M characters')
    p=Audit(); p.feed(html); p.close()
    title=''.join(p.title).strip()
    checks={'nonempty_title':p.title_count==1 and bool(title),'one_h1':p.h1==1,'one_nonempty_description':len(p.desc)==1 and bool(p.desc[0]),'one_nonempty_canonical':len(p.canonical)==1 and bool(p.canonical[0]),'image_alt_attributes':p.missing_alt==0}
    return {'checks':checks,'failed':[k for k,v in checks.items() if not v],'h1_count':p.h1,'images':p.images,'missing_alt':p.missing_alt,'scope':'static HTML only'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('html',type=Path); a=p.parse_args()
    with a.html.open(encoding='utf-8') as f: data=f.read(2_000_001)
    print(json.dumps(audit(data),indent=2))
if __name__=='__main__': main()
