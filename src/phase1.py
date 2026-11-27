"""Run from repository root: python -m src.phase1."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import platform
import importlib.metadata
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import arabic_reshaper
from bidi.algorithm import get_display
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from .preprocess import tokens, candidates, references

ROOT = Path(__file__).resolve().parents[1]
def rtl(x):
    return get_display(arabic_reshaper.reshape(str(x)))

def main():
    path = ROOT/'data/raw/preprocessed_categorised_data.xlsx'
    df = pd.read_excel(path).fillna('')
    expected = ['الموضوعات','الملخص','النص','التصنيف_العربي','Category_English']
    if list(df.columns) != expected:
        raise ValueError(f'Unexpected schema: {list(df.columns)}')
    out = ROOT/'reports'; figs = out/'figures'; figs.mkdir(parents=True, exist_ok=True)
    lengths = {c:df[c].map(lambda x:len(tokens(x))) for c in ['الملخص','النص']}
    keys = df['الملخص'].map(lambda x:' '.join(tokens(x)))
    valid = keys.ne('') & df['الموضوعات'].map(lambda x:bool(references(x)))
    keep = valid & ~keys.duplicated()
    usable = df.loc[keep].copy()
    train, rest = train_test_split(usable.index.to_numpy(), test_size=.3, random_state=42)
    dev, test = train_test_split(rest, test_size=.5, random_state=42)
    split = {int(i):name for name,idx in [('train',train),('dev',dev),('test',test)] for i in idx}
    vectorizer = TfidfVectorizer(analyzer=candidates, sublinear_tf=True, min_df=1, norm='l2')
    vectorizer.fit(df.loc[train,'الملخص'])
    names = vectorizer.get_feature_names_out()
    matrix = vectorizer.transform(df.loc[dev,'الملخص'])
    metrics = {}; examples=[]
    for k in [5,10]:
        scores=[]
        for row,i in enumerate(dev):
            v=matrix.getrow(row)
            order=sorted(zip(v.indices,v.data), key=lambda z:(-z[1],names[z[0]]))[:k]
            pred=[str(names[j]) for j,_ in order]; gold=references(df.at[i,'الموضوعات'])
            hit=len(set(pred)&set(gold)); p=hit/len(pred) if pred else 0; r=hit/len(gold)
            scores.append((p,r,2*p*r/(p+r) if p+r else 0))
            if k==5 and row<5:
                examples.append({'source_excel_row':int(i)+2,'summary':df.at[i,'الملخص'],'predicted':pred,'reference':gold})
        metrics[str(k)]=dict(zip(['precision','recall','f1'],np.mean(scores,axis=0).tolist()))
    coverage=[]; bigram_coverage=[]
    for i in dev:
        gold=references(df.at[i,'الموضوعات']); text=' '+' '.join(tokens(df.at[i,'الملخص']))+' '
        coverage.extend((' '+g+' ') in text for g in gold)
        pool=set(candidates(df.at[i,'الملخص']))
        bigram_coverage.extend(g in pool for g in gold)
    stats = {'rows':len(df),'columns':expected,'blank_cells':{c:int(df[c].astype(str).str.strip().eq('').sum()) for c in expected},
             'exact_duplicate_rows':int(df.duplicated().sum()),'duplicate_normalized_summaries':int(keys.duplicated().sum()),
             'usable_unique_summaries':len(usable),'categories':int(df.Category_English.nunique()),
             'full_texts_at_excel_character_limit':int(df['النص'].str.len().eq(32767).sum()),
             'reference_fields_containing_summary_marker':int(df['الموضوعات'].str.contains('الملخص').sum()),
             'lengths_arabic_tokens':{c:s.describe(percentiles=[.5,.9,.95]).to_dict() for c,s in lengths.items()},
             'split_counts':dict(Counter(split.values())), 'seed':42,
             'dev_macro_exact_match':metrics,'dev_gold_present_in_summary_fraction':float(np.mean(coverage)),
             'dev_gold_candidate_coverage_fraction':float(np.mean(bigram_coverage)),
             'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
             'versions':{p:importlib.metadata.version(p) for p in ['pandas','scikit-learn','matplotlib','openpyxl']},'python':platform.python_version()}
    (out/'statistics.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
    (out/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2))
    pd.DataFrame([{'source_excel_row':i+2,'split':s} for i,s in sorted(split.items())]).to_csv(ROOT/'data/processed/splits.csv',index=False)
    usable.assign(source_excel_row=usable.index+2,split=[split[i] for i in usable.index],normalized_summary=usable['الملخص'].map(lambda x:' '.join(tokens(x)))).to_json(ROOT/'data/processed/cases.jsonl',orient='records',lines=True,force_ascii=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140})
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for ax,(c,s) in zip(axes,lengths.items()):
        ax.hist(s,bins=45,color='#147d92'); ax.set_yscale('log'); ax.set_title('Summary length' if c=='الملخص' else 'Case text length'); ax.set_xlabel('Arabic tokens'); ax.set_ylabel('Cases (log scale)')
    fig.tight_layout(); fig.savefig(figs/'lengths.png'); plt.close(fig)
    counts=df.Category_English.value_counts().head(10).sort_values()
    fig,ax=plt.subplots(figsize=(10,5)); ax.barh([rtl(x) for x in counts.index],counts.values,color='#147d92'); ax.set_title('Ten largest source categories'); ax.set_xlabel('Cases'); fig.tight_layout(); fig.savefig(figs/'categories.png'); plt.close(fig)
    common=Counter(w for x in df['الملخص'] for w in candidates(x) if ' ' not in w).most_common(15)[::-1]
    fig,ax=plt.subplots(figsize=(9,5)); ax.barh([rtl(w) for w,n in common],[n for w,n in common],color='#147d92'); ax.set_title('Most frequent summary words after stopword filtering'); ax.set_xlabel('Occurrences'); fig.tight_layout(); fig.savefig(figs/'terms.png'); plt.close(fig)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
