import re,glob,os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/src/inch/more'))
s=open('last_lines.ts').read();t=s[s.index('`')+1:s.index("`;")];have=set();n={};sc=''
for r in t.strip().split('\n'):
    if '|' not in r: sc=r.strip();continue
    w=r.split('|')[0];w=w if w in('you','maia','adam','jonas') else 'x_'+w;n[sc,w]=n.get((sc,w),0)+1;have.add(f'{sc}.{w}.{n[sc,w]}')
used=set(re.findall(r"'((?:S29[bc]?|S3\d[a-e]?|S30b|E[12][bc]?)\.[a-z_]\w*\.\d+)'",'\n'.join(open(f).read() for f in glob.glob('*.ts') if 'last_' not in f and not re.match(r's(0|1|2[0-8])',f))))
print('said but not written:',sorted(used-have));print('written but never said:',sorted(have-used))
