#!/usr/bin/env -S python3 -I -B
"""prune.py <checkout> [--undo|--dry]

Marks source folders a recovery never builds with .find-ignore, which Soong's
finder skips, so its analysis takes 7.4 GB of memory where it took over 8 and
stalled, with 10,207 Android.bp files. Nothing is deleted. A cut folder that
declares a flag or a team some kept file names is kept, and the cut goes around
it; repeated until no kept file names a missing one."""
import json, os, re, sys

top = os.path.abspath(sys.argv[1]); undo = '--undo' in sys.argv; dry = '--dry' in sys.argv
os.chdir(top); REC = '.fox-prune'

def children(d): return sorted(e.path for e in os.scandir(d) if e.is_dir(follow_symlinks=False)) if os.path.isdir(d) else []
before = {l.strip() for l in open(REC)} if os.path.exists(REC) else set()
def unmark(folders):
    for d in folders:
        try: os.remove(os.path.join(d, '.find-ignore'))
        except (FileNotFoundError, NotADirectoryError): pass
if undo:
    unmark(before)
    if before: os.remove(REC)
    sys.exit()

cut = set()
cut |= {d for d in children('cts') if d != 'cts/tests'} | {d for d in children('cts/tests') if d != 'cts/tests/mediapc'}
cut |= {d for d in children('test') if d != 'test/app_compat'}
cut |= set('''art/test development/samples development/apps packages/apps packages/providers packages/services
packages/inputmethods packages/screensavers packages/wallpapers frameworks/base/tests frameworks/base/packages
frameworks/base/services frameworks/base/media/tests frameworks/libs/binary_translation frameworks/opt/car
external/cronet external/noto-fonts external/android_onboarding external/sdv
prebuilts/vndk prebuilts/sdk/current/androidx prebuilts/sdk/current/support prebuilts/sdk/current/extras
prebuilts/sdk/current/aaos-libs prebuilts/sdk/current/androidx-legacy
frameworks/base/apct-tests bionic/tests bionic/benchmarks system/apex/tests
hardware/interfaces/automotive hardware/interfaces/tv'''.split())
cut |= {'hardware/interfaces/' + m for m in '''audio biometrics bluetooth broadcastradio camera contexthub gnss
neuralnetworks nfc radio renderscript soundtrigger tetheroffload uwb wifi'''.split()}
cut |= set(children('frameworks/av'))
cut |= {'packages/modules/' + m for m in '''AdServices AppSearch Bluetooth DeviceLock HealthFitness ImsMedia IntentResolver
IPsec Media OnDevicePersonalization Permission Profiling RemoteKeyProvisioning Scheduling StatsD Telephony Uwb Wifi'''.split()}
SKIP = {'out', '.repo', '.git'}
bp = []                                     # every Android.bp there is
CACHE = '.fox-dirs'                         # the walk, kept: it takes minutes on a hard disk; a sync makes it old
if os.path.exists(CACHE) and any(os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(CACHE)
                                 for f in ('.repo/project.list', '.repo/.repo_fetchtimes.json')): os.remove(CACHE)
if os.path.exists(CACHE): walk = [(d, [], fs) for d, fs in json.load(open(CACHE))]
else: walk = os.walk('.')
kept = []
for d, ds, fs in walk:
    ds[:] = [x for x in ds if x not in SKIP and not os.path.islink(os.path.join(d, x))]
    if d == '.': ds[:] = [x for x in ds if x != 'out']
    d = os.path.normpath(d); parts = d.split('/')
    if parts[-1] == 'vts' and d.startswith('hardware/interfaces/'): cut.add(d)
    if parts[-1] in ('tests', 'test', 'benchmarks', 'fuzzer', 'fuzzers') and d.startswith(('frameworks/av/', 'frameworks/native/', 'frameworks/hardware/')): cut.add(d)
    if '.out-dir' in fs: ds[:] = []; continue
    if 'Android.bp' in fs: bp.append(d)
    if 'Android.bp' in fs or d in cut: kept.append((d, [f for f in fs if f == 'Android.bp']))
if not os.path.exists(CACHE): json.dump(kept, open(CACHE, 'w'))
cut = {c for c in cut if os.path.isdir(c)}
# Kept inside a cut folder: the image's steps name a module there. All of them, once the analysis is done:
#   ninja -f out/combined-<product>.ninja -t commands recoveryimage | grep 'missing dependencies'
KEEP = ['test/vts-testcase/hal/treble/vintf/libvts_vintf_test_common']

KINDS = 'aconfig_declarations|team|soong_config_module_type|soong_config_string_variable|soong_config_bool_variable'
info = {}
for d in bp:
    t = '\n'.join(open(e.path, errors='replace').read() for e in os.scandir(d) if e.name.endswith('.bp') and e.is_file())
    t = re.sub(r'//[^\n]*', '', t)          # AconfigFlags.bp and its like are pulled in by Android.bp
    defs = set(re.findall(r'^(?:%s)\s*\{[^}]*?\bname:\s*"([^"]+)"' % KINDS, t, re.M | re.S))
    refs = {r.split(':')[-1] for r in re.findall(r'\b(?:aconfig_declarations|default_team|team):\s*"([^"]+)"', t)}
    info[d] = defs, refs
home = {}
for d, (defs, _) in info.items():
    for n in defs: home.setdefault(n, d)

def hidden(d):
    p = d
    while p and p != '.':
        if p in cut: return p
        p = os.path.dirname(p)
def reopen(h):                              # open the cut folder, cut what lies beside the way
    while (c := hidden(h)):
        cut.discard(c)
        if c != h:
            nxt = os.path.join(c, os.path.relpath(h, c).split('/')[0])
            cut.update(x for x in children(c) if x != nxt and x.split('/')[-1] not in SKIP)
            if nxt != h: cut.add(nxt)
        else: cut.update(children(c))
for h in KEEP:
    if hidden(h) != h: reopen(h)
    cut.discard(h)
rnd = 0
while True:
    rnd += 1; seen = [d for d in bp if not hidden(d)]
    have = set().union(*(info[d][0] for d in seen)); want = set().union(*(info[d][1] for d in seen))
    miss = {n for n in want - have if n in home}
    if not miss: break
    for n in sorted(miss):
        reopen(home[n]); print('kept for %s: %s' % (n, home[n]))
cut = {c for c in cut if not (os.path.dirname(c) and hidden(os.path.dirname(c)))}
print('rounds %d, folders cut %d, Android.bp %d of %d' % (rnd, len(cut), len([d for d in bp if not hidden(d)]), len(bp)))
nowhere = sorted(want - have); print('named, declared nowhere:', nowhere[:20])
if not dry:
    unmark(before - cut)                    # only what differs is touched, or Soong analyses again
    for c in cut:
        if not os.path.exists(os.path.join(c, '.find-ignore')): open(os.path.join(c, '.find-ignore'), 'w').close()
    with open(REC, 'w') as f: f.writelines(c + '\n' for c in sorted(cut))
