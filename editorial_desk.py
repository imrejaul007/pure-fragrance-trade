"""Private briefs, draft versions and technical checks on immutable updates."""
from datetime import date
import json
from portal import EDIT, a, area, h, inp, select, stamp, sub
from trade import check, digest, log, now, one, today, url


def notice(item):
    return ('<section class="notice"><strong>Editorial update</strong>'+sub(item['text'])+
            sub(item.get('byline','')+' · '+item.get('release','')+' · Review by '+item.get('due',''))+
            (a(item['evidence'],'Source') if item.get('evidence') else sub('Source still required'))+'</section>')


def compose(v):
    choices={k:v.titles[k] for k in EDIT if k!='calculator'}
    item={}
    selected=''
    prior=v.q.get('draft','')
    if prior:
        row=one(v.db,"SELECT * FROM revisions WHERE kind='article' AND id=? AND state='draft' AND owner=?",prior,v.uid)
        check(row,'This draft is unavailable. Open the latest version.')
        selected=row['subject']
        item=json.loads(row['payload'])
        item['brief']=one(v.db,'SELECT brief FROM editorial_work WHERE revision=?',prior)[0]
    controls=select('item','Page',choices,selected)+area('brief','Private brief and questions to verify',item.get('brief',''),False)
    controls+=area('text','Editorial update',item.get('text',''),False)
    controls+=inp('evidence','Public source','url',item.get('evidence',''),False)
    controls+=inp('release','Release on or after (UTC)','date',item.get('release',str(today())),False)
    controls+=inp('due','Next review','date',item.get('due',''),False)
    controls+=inp('byline','Approved byline',v=item.get('byline',''),req=False)
    controls+=inp('description','Search description',v=item.get('description',''),req=False,attrs='maxlength="165"')
    controls+=select('step','Next step',{'draft':'Save a private draft and preview','review':'Send for independent review'})
    return (h('Prepare an update')+sub('Only you can see an unfinished draft. When submitted, the brief stays with staff. The public preview shows the proposed update. Technical checks apply to this version alone.')+
            v.form('propose',controls,'Continue',kind='article',prior=prior))


def save(v,f):
    path=f.get('item','')
    check(path in EDIT and path!='calculator')
    prior=f.get('prior','')
    if prior:
        check(one(v.db,"SELECT id FROM revisions WHERE id=? AND owner=? AND kind='article' AND state='draft' AND subject=?",prior,v.uid,path),
              'Draft changed. Reopen the latest draft for this page.')
    step=f.get('step','review')
    check(step in ('draft','review'))
    draft=step=='draft'
    brief=f.get('brief','')
    check(len(brief)<=12000,'Shorten the private brief.')
    limits={'text':12000,'byline':240,'evidence':2000,'release':10,'due':10,'description':165}
    payload={key:f.get(key,'') for key in limits}
    for key,limit in limits.items():
        check(len(payload[key])<=limit,'Shorten '+key+' before saving.')
        if not draft and key!='description':check(payload[key],'Complete '+key+' before review.')
    check(brief or payload['text'],'Add a brief or a draft first.')
    if payload['evidence']:url(payload['evidence'])
    if not draft:
        check(today()<=date.fromisoformat(payload['release'])<date.fromisoformat(payload['due']),
              'Choose today or later and a subsequent review date.')
    raw=json.dumps(payload,ensure_ascii=False,sort_keys=True)
    state='draft' if draft else 'pending'
    if not draft:
        check(not one(v.db,"SELECT id FROM revisions WHERE kind='article' AND subject=? AND payload=? AND state IN ('pending','scheduled','published')",path,raw),
              'This update is already submitted. Check the history below.')
    rid=v.db.execute("INSERT INTO revisions(kind,subject,payload,state,owner,created) VALUES('article',?,?,?,?,?)",
                     (path,raw,state,v.uid,now())).lastrowid
    v.db.execute('INSERT INTO editorial_work(revision,brief,previous) VALUES(?,?,?)',(rid,brief,prior or None))
    if prior:v.db.execute("UPDATE revisions SET state='superseded' WHERE id=?",(prior,))
    log(v.db,v.uid,'draft saved' if draft else 'proposed',str(rid))
    out=h(('Private draft #' if draft else 'Review reference #')+str(rid))+sub(v.titles[path])+notice(payload)
    if draft:out+=a('/admin/content?draft='+str(rid),'Continue editing')+' · '
    return out+a('/admin/content','Editorial desk')


def fingerprint(row):
    return digest(row['subject']+'\n'+row['payload'])


def technical(v,f):
    row=one(v.db,"SELECT * FROM revisions WHERE kind='article' AND state='pending' AND id=?",f.get('ref',''))
    check(row and row['owner']!=v.uid,'A different staff member must check this revision.')
    note=f.get('note','')
    check(0<len(note)<=4000 and f.get('consent')=='yes','Record the evidence checked and confirm the review.')
    check(json.loads(row['payload']).get('due','')>=str(today()),'This revision has expired.')
    v.db.execute('''INSERT INTO editorial_work(revision,brief) VALUES(?, '') ON CONFLICT DO NOTHING''',(row['id'],))
    check(v.db.execute('''UPDATE editorial_work SET technical_by=?,technical_note=?,checked=?,fingerprint=?
                        WHERE revision=? AND technical_by IS NULL''',(v.uid,note,now(),fingerprint(row),row['id'])).rowcount,
          'Already checked. Submit a new revision if the evidence changes.')
    log(v.db,v.uid,'technical review',str(row['id']))


def signed(db,row):
    doc=one(db,'SELECT * FROM editorial_work WHERE revision=?',row['id'])
    return bool(doc and doc['technical_by'] and doc['technical_by']!=row['owner'] and
                doc['fingerprint']==fingerprint(row) and one(db,
                    "SELECT 1 FROM users WHERE id=? AND active AND verified AND role IN ('admin','reviewer')",doc['technical_by']))


def details(v,row):
    from portal import agree
    rid=row['id']
    doc=one(v.db,'SELECT * FROM editorial_work WHERE revision=?',rid)
    payload=json.loads(row['payload'])
    out=h('Update preview')+notice(payload)
    if doc:
        out+=sub('Staff brief · '+(doc['brief'] or 'None recorded'))
        if doc['previous']:out+=sub('Based on draft #'+str(doc['previous']))
        if doc['technical_by']:
            out+=sub('Technical check by #'+str(doc['technical_by'])+' · '+stamp(doc['checked']))+sub(doc['technical_note'])
        if row['state']=='draft':out+=a('/admin/content?draft='+str(rid),'Continue editing')
    if row['state']=='pending' and row['owner']!=v.uid and not (doc and doc['technical_by']):
        out+=v.form('technical-review',area('note','Technical checks and limitations (staff only)')+
                    agree('I checked the cited source, figures and scope of the claims.'),
                    'Record technical check',ref=rid)
    if row['reviewer']:out+=sub('Editorial decision by #'+str(row['reviewer'])+' · '+stamp(row['published']))
    return out
