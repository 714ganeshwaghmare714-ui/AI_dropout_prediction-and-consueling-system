"""Train/evaluate a model from labelled historical data or a synthetic demo sample."""
import argparse, json, os
from datetime import datetime, timezone
import joblib, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES=["attendance_percentage","internal_marks","previous_gpa","current_gpa","backlogs","failed_subjects","assignment_completion"]
def synthetic_data(n=1000,seed=42):
    r=np.random.default_rng(seed); x=pd.DataFrame({"attendance_percentage":r.uniform(35,100,n),"internal_marks":r.uniform(20,100,n),"previous_gpa":r.uniform(0,10,n),"current_gpa":r.uniform(0,10,n),"backlogs":r.poisson(1.1,n),"failed_subjects":r.poisson(.8,n),"assignment_completion":r.uniform(20,100,n)})
    score=(-.035*x.attendance_percentage-.025*x.internal_marks-.25*x.current_gpa-.08*x.previous_gpa+.22*x.backlogs+.25*x.failed_subjects-.018*x.assignment_completion+4.2)
    p=1/(1+np.exp(-score)); x["dropout"]=(r.random(n)<p).astype(int); return x
def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--data",help="CSV with features and dropout column (1=dropout, 0=continued)"); parser.add_argument("--synthetic-demo",action="store_true",help="Train only a clearly labelled synthetic demonstration model"); parser.add_argument("--output",default=os.path.join(os.path.dirname(__file__),"saved_models","dropout_model.joblib")); args=parser.parse_args()
    if bool(args.data)==args.synthetic_demo: parser.error("Provide exactly one of --data or --synthetic-demo")
    data=synthetic_data() if args.synthetic_demo else pd.read_csv(args.data)
    if "dropout" not in data or not set(FEATURES).issubset(data): parser.error("CSV must contain dropout and all seven documented feature columns")
    data=data[FEATURES+["dropout"]].apply(pd.to_numeric,errors="coerce").dropna(subset=["dropout"])
    data=data.dropna(subset=FEATURES,how="all"); y=data.dropout.astype(int)
    if set(y.unique())!={0,1} or y.value_counts().min()<2: parser.error("Need at least two examples for each dropout label")
    x=data[FEATURES]; xtrain,xtest,ytrain,ytest=train_test_split(x,y,test_size=.25,random_state=42,stratify=y)
    candidates={"logistic_regression":make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LogisticRegression(class_weight="balanced",max_iter=2000)),"random_forest":make_pipeline(SimpleImputer(strategy="median"),RandomForestClassifier(n_estimators=300,class_weight="balanced",random_state=42,min_samples_leaf=3))}
    reports={}; best=None; best_recall=-1
    for name,model in candidates.items():
        model.fit(xtrain,ytrain); pred=model.predict(xtest); report=classification_report(ytest,pred,output_dict=True,zero_division=0); reports[name]={"classification_report":report,"confusion_matrix":confusion_matrix(ytest,pred).tolist()}
        recall=report.get("1",{}).get("recall",0)
        if recall>best_recall: best,best_recall=(name,model),recall
    os.makedirs(os.path.dirname(os.path.abspath(args.output)),exist_ok=True)
    artifact={"model":best[1],"features":FEATURES,"model_version":datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),"model_name":best[0],"data_source":"synthetic_demo" if args.synthetic_demo else "historical_labeled_data","evaluation":reports}
    joblib.dump(artifact,args.output); print(json.dumps({"saved_to":args.output,"source":artifact["data_source"],"selected_model":best[0],"evaluation":reports},indent=2))
if __name__=="__main__": main()
