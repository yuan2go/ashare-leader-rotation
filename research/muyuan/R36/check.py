# Run from root with r34 original inputs.
import os,sys
import pandas as pd,numpy as np
os.chdir('r34')
sys.path.insert(0,os.getcwd())
from build import feat,labels,U
p=pd.read_csv('panel.csv.gz',dtype={'code':str})
for k in U.index:
 x=feat(k).join(labels(k)).reset_index(drop=True)
 y=p[p.code==k].reset_index(drop=True)
 for col in ['end5','end10','end20']:
  x[col]=x[col].fillna('')
  y[col]=y[col].fillna('')
 pd.testing.assert_frame_equal(x,y,check_dtype=False,atol=1e-10,rtol=1e-10)
 print(k,len(y))
