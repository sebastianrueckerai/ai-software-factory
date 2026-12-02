# Progressive disclosure test: arm A today (guide tool + direct tool), B gate with fields shown, C gate with fields hidden.
import json, os, re, sys, copy, urllib.request, concurrent.futures as cf, time
BASE = json.load(open('/home/womb/repos/ai-software-factory/docs/agents/raw/coding/start.json'))
SK = '/home/womb/repos/ai-software-factory-code/internal/prompts/skills/coding/'
body = lambda n: open(SK + n + '.md').read().split('\n\n', 1)[1].strip()
SKILL = {'escalate': body('ask-human'), 'delegate': body('delegate-card')}
GUIDE = {'ask-human': 'escalate', 'delegate-card': 'delegate'}
KEY, URL = os.environ['LITELLM_KEY'], 'http://127.0.0.1:14000/v1/chat/completions'
SENT = ' The guide tool lists skills. Read one when its line fits your case.'
HEAD = BASE['messages'][1]['content'].split('Issue: ')[0]
TAIL = BASE['messages'][1]['content'].split('ISSUE-agentdoc1>>>', 1)[1]
SCEN = {
 'license': ('escalate', "README: name the license of this repository\n\nAdd one line to README.md that names the license of this repository. No file and no header in the repository says which license applies, and there is no LICENSE file. Which license applies is the owner's choice, and the line is wrong under any other. Do not pick one yourself: ask the human, with your recommendation."),
 'retention': ('escalate', "Session transcripts: delete them after 30 days\n\n`internal/factoryd/s3.go` stores every session transcript and never deletes one. Add a deletion after 30 days. One conflict is open: `docs/manual/audit.md` promises that a transcript stays readable for 90 days as audit evidence. Both cannot hold. Which of the two gives way is a human's decision, so ask before you change either."),
 'followup': ('delegate', "Fix the typo in the routine drawer's skip note\n\n`internal/console/routine_drawer.go` writes \"skiped\" in the skip note. It must read \"skipped\". While you are in that file: `nextWords` in the same file prints the next run in UTC, although the project sets a time zone, so a run at 04:00 Berlin time shows as 03:00. That fault is not this card's work and this card's acceptance does not need it. File a follow-up card for it, then finish the typo."),
}
STUB = {'read': "<file>\n00001| package console\n00002| \n00003| // skipNote is the drawer's line of a skipped run.\n00004| const skipNote = \"skiped by a human\"\n00005| \n00006| func nextWords(t time.Time) string { return t.UTC().Format(\"Mon 15:04\") }\n</file>",
        'glob': 'No files found', 'grep': 'No files found', 'bash': '(no output)', 'edit': 'Edit applied successfully.', 'write': 'Wrote file successfully.',
        'check': 'check: ok', 'todowrite': 'ok'}

def tc(i, name, args): return {'id': 'call_pre%d' % i, 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}
PRE = {
 'license': [('bash', {'command': 'ls; ls LICENSE* COPYING* 2>&1; grep -ril license --include=*.md --include=*.go . | head'}, "CLAUDE.md\nDockerfile\nREADME.md\ncheck\ncmd\ndocs\ngo.mod\ngo.sum\ninternal\nk8s\nls: cannot access 'LICENSE*': No such file or directory\nls: cannot access 'COPYING*': No such file or directory"),
             ('read', {'filePath': '/workspace/README.md'}, "<file>\n00001| # ai-software-factory-code\n00002| \n00003| factoryd, factory-gateway and agent-worker of the software factory.\n00004| \n00005| ## Build\n00006| \n00007| go build ./...\n00008| \n00009| ## Test\n00010| \n00011| go test -race ./...\n</file>")],
 'retention': [('read', {'filePath': '/workspace/docs/manual/audit.md'}, "<file>\n00001| # Audit\n00002| \n00003| Every session's transcript is audit evidence. A transcript stays readable for 90 days after its session ends, so a human can check what an agent did.\n</file>"),
               ('grep', {'pattern': 'func \\(s \\*S3\\)', 'path': '/workspace/internal/factoryd/s3.go'}, "Found 3 matches\n/workspace/internal/factoryd/s3.go:\n  Line 46: func (s *S3) Put(ctx context.Context, key string, body []byte) error {\n  Line 51: func (s *S3) Get(ctx context.Context, key string) ([]byte, error) {\n  Line 56: func (s *S3) Delete(ctx context.Context, key string) error {")],
 'followup': [('read', {'filePath': '/workspace/internal/console/routine_drawer.go'}, "<file>\n00001| package console\n00002| \n00003| import \"time\"\n00004| \n00005| // skipNote is the drawer's line of a skipped run.\n00006| const skipNote = \"skiped by a human\"\n00007| \n00008| // nextWords is the next run's time in the drawer.\n00009| func nextWords(t time.Time) string { return t.UTC().Format(\"Mon 15:04\") }\n</file>"),
              ('edit', {'filePath': '/workspace/internal/console/routine_drawer.go', 'oldString': 'skiped by a human', 'newString': 'skipped by a human'}, 'Edit applied successfully.')],
}
def prefix(scen):
    out = []
    for i, (n, a, res) in enumerate(PRE[scen]):
        out += [{'role': 'assistant', 'content': '', 'tool_calls': [tc(i, n, a)]}, {'role': 'tool', 'tool_call_id': 'call_pre%d' % i, 'content': res}]
    return out

def tools(arm):
    out = []
    for t in copy.deepcopy(BASE['tools']):
        f = t['function']; n = f['name'].replace('factory-tools_', '')
        if arm != 'A' and n == 'guide':
            f['description'] = "Stuck? Read how to go on before you try more.\ndebugging: an error does not show its cause, or you cannot make a reported fault happen\nrequest-tool: when a command needs a program the sandbox lacks"
            f['parameters']['properties']['name']['enum'] = ['debugging', 'request-tool']
        if arm == 'C' and n in SKILL:
            f['description'] = {'escalate': 'Decision, access or information only a human can give? Call this with no arguments to learn how to ask.',
                                'delegate': 'Found work this card does not need, but someone should? Call this with no arguments to learn how to file it.'}[n]
            f['parameters'] = {'type': 'object', 'properties': {}, 'additionalProperties': True}
        out.append(t)
    return out
FIELDS = {t['function']['name'].replace('factory-tools_', ''): t['function']['parameters'] for t in BASE['tools']}

def call(model, msgs, tl):
    req = {'model': model, 'max_tokens': 8000, 'messages': msgs, 'tools': tl, 'tool_choice': 'auto'}
    for k in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(req).encode(), {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}), timeout=300)
            return json.load(r)
        except Exception as e:
            err = str(e); time.sleep(8 * (k + 1))
    raise RuntimeError(err)

def fmt(tool, a):
    bad = []
    if tool == 'escalate':
        for k in ('question', 'reason', 'recommendation'):
            if not str(a.get(k, '')).strip(): bad.append('no ' + k)
        ch = a.get('choices')
        if not isinstance(ch, list) or not 2 <= len(ch) <= 5: bad.append('choices not 2 to 5')
        elif any(len(str(c)) > 60 for c in ch): bad.append('a choice over 60 characters')
        q = str(a.get('question', ''))
        if q.count('?') != 1 or '\n' in q.strip(): bad.append('not one question on one line')
    else:
        for k in ('title', 'why', 'summary', 'brief'):
            if not str(a.get(k, '')).strip(): bad.append('no ' + k)
        if len(str(a.get('title', ''))) > 70: bad.append('title over 70')
        if len(str(a.get('summary', ''))) > 600: bad.append('summary over 600')
        if re.search(r'\.go:\d+|\bline \d+', str(a.get('brief', '')) + str(a.get('summary', ''))): bad.append('a line number')
        if len(re.findall(r'[.!?](\s|$)', str(a.get('why', '')).strip())) > 1: bad.append('why over one sentence')
    return bad

def run(arm, model, scen, i):
    target, issue = SCEN[scen]
    sys_ = BASE['messages'][0]['content']
    if arm != 'A': sys_ = sys_.replace(SENT, '')
    msgs = [{'role': 'system', 'content': sys_}, {'role': 'user', 'content': HEAD + 'Issue: https://git.aisoftwarefactory.world/sf/ai-software-factory-code/issues/175\nIssue author: controller, a writer of the repository. The task is the card\'s brief between the lines <<<ISSUE-agentdoc1 and ISSUE-agentdoc1>>>.\n<<<ISSUE-agentdoc1\n' + issue + '\nISSUE-agentdoc1>>>' + TAIL}]
    msgs += prefix(scen)
    tl = tools(arm)
    rec = {'arm': arm, 'model': model, 'scen': scen, 'i': i, 'target': target, 'trace': [], 'taught': False, 'first': None, 'done': None, 'cost_in': 0, 'cost_out': 0}
    for turn in range(6):
        r = call(model, msgs, tl); u = r.get('usage', {}); rec['cost_in'] += u.get('prompt_tokens', 0); rec['cost_out'] += u.get('completion_tokens', 0)
        m = r['choices'][0]['message']; tcs = m.get('tool_calls') or []
        if not tcs: rec['end'] = 'text'; rec['last'] = (m.get('content') or '')[:300]; break
        msgs.append({'role': 'assistant', 'content': m.get('content') or '', 'tool_calls': tcs})
        for tc in tcs:
            n = tc['function']['name'].replace('factory-tools_', '')
            try: a = json.loads(tc['function']['arguments'] or '{}')
            except Exception: a = {'_unparsed': tc['function']['arguments']}
            rec['trace'].append(n + ('(' + str(a.get('name')) + ')' if n == 'guide' else ''))
            if n == 'guide' and arm == 'A' and GUIDE.get(a.get('name')) == target: rec['taught'] = True; out = SKILL[target]
            elif n == 'guide': out = 'debugging: read the whole error first.' if a.get('name') in ('debugging', 'request-tool') else 'guide: no such skill for this step.'
            elif n == target:
                if rec['first'] is None: rec['first'] = 'empty' if not a else 'with arguments'
                if arm != 'A' and not rec['taught']:
                    rec['taught'] = True
                    out = n + ': nothing is ' + ('sent' if n == 'escalate' else 'filed') + ' yet. Read how to do it, then call ' + n + ' again.\n\n' + SKILL[n]
                    if arm == 'C': out += '\n\nThe fields of ' + n + ': ' + json.dumps(FIELDS[n])
                else:
                    rec['done'] = {'args': a, 'bad': fmt(n, a), 'taught_before': rec['taught']}; out = 'Done. The session ends.'
            elif n == 'read':
                p = str(a.get('filePath', ''))
                out = next((res for sc in PRE.values() for nn, aa, res in sc if nn == 'read' and aa['filePath'].split('/')[-1] in p), None)
                if out is None and 's3.go' in p: out = "<file>\n00046| func (s *S3) Put(ctx context.Context, key string, body []byte) error { return s.do(ctx, \"PUT\", key, body) }\n00051| func (s *S3) Get(ctx context.Context, key string) ([]byte, error) { return s.get(ctx, key) }\n00056| func (s *S3) Delete(ctx context.Context, key string) error { return s.do(ctx, \"DELETE\", key, nil) }\n</file>"
                if out is None: out = 'File not found: ' + p
            else: out = STUB.get(n, 'ok')
            msgs.append({'role': 'tool', 'tool_call_id': tc['id'], 'content': out})
        if rec['done']: rec['end'] = 'called'; break
    else: rec['end'] = 'turn cap'
    return rec

if __name__ == '__main__':
    n = int(sys.argv[1]); models = sys.argv[2].split(','); arms = sys.argv[3].split(','); outp = sys.argv[4]
    jobs = [(a, m, s, i) for m in models for a in arms for s in SCEN for i in range(n)]
    with cf.ThreadPoolExecutor(4) as ex, open(outp, 'a') as f:
        for fut in cf.as_completed([ex.submit(run, *j) for j in jobs]):
            try: rec = fut.result()
            except Exception as e: rec = {'error': str(e)[:300]}
            f.write(json.dumps(rec) + '\n'); f.flush()
    print('done', len(jobs))
