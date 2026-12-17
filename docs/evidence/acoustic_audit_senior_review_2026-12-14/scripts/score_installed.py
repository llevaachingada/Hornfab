import sys,json,time,traceback
sys.path.insert(0,r'C:/Users/hunte/Hrns/hornlab-search')
from hornlab_search.system import speaker_score as ss
out=[]
for c in ss.find_cases(r'C:/Users/hunte/Hrns/hornlab-search/system_runs'):
    t=time.time()
    try:
        s=ss.score_case(c)
        d=s.diagnostics
        if not out: 
            print([k for k in vars(s)] if hasattr(s,'__dict__') else dir(s)); print({k:(v if not isinstance(v,(dict,list)) else (list(v)[:14] if isinstance(v,dict) else len(v))) for k,v in d.items()})
            print(s.choice)
        out.append(dict(case=str(c).replace('\\','/').split('system_runs/')[1],l=s.l_spk,diag=d,choice=str(s.choice),terms={k:v for k,v in s.terms.items() if isinstance(v,(int,float,str))}))
    except Exception as e:
        out.append(dict(case=str(c).replace('\\','/').split('system_runs/')[1],err=repr(e)[:300]))
    print(out[-1]['case'],out[-1].get('l'),out[-1].get('err'),round(time.time()-t,1),flush=True)
json.dump(out,open(sys.argv[1],'w'),default=str)
