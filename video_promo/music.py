import numpy as np, wave, sys
SR=44100
total=float(open('trans.txt').read().split('\n')[1]) if False else float(sys.argv[1])
trans=[float(x) for x in sys.argv[2].split(',')]
n=int(SR*total); out=np.zeros((n,2))
bpm=112; beat=60/bpm
def env(len_s,a=.005,d=.3):
    t=np.arange(int(len_s*SR))/SR; return np.minimum(t/a,1)*np.exp(-t/d), t
def add(sig,start,pan=0.,g=1.):
    i=int(start*SR); j=min(n,i+len(sig))
    if i>=n: return
    s=sig[:j-i]*g; out[i:j,0]+=s*(1-pan)/1; out[i:j,1]+=s*(1+pan)/1
def note(f): return 440*2**((f-69)/12)
# progression C - G - Am - F (2 bars each chord = 8 beats? use 1 bar = 4 beats)
chords=[[60,64,67],[55,59,62],[57,60,64],[53,57,60]]
bass=[36,43,45,41]
bar=4*beat; t=0; k=0
while t<total:
    c=chords[k%4]
    # pad
    e,tt=env(bar,.25,2.5); pad=sum(np.sin(2*np.pi*note(m)*tt)+.3*np.sin(2*np.pi*note(m)*2.003*tt) for m in c)*e*.05
    add(pad,t)
    # bass on beats 1 and 3
    for b in (0,2):
        e,tt=env(beat*1.8,.005,.35); add(np.sin(2*np.pi*note(bass[k%4])*tt)*e*.32,t+b*beat)
    # pluck arpeggio 8ths
    arp=[c[0]+12,c[1]+12,c[2]+12,c[1]+12,c[0]+24,c[2]+12,c[1]+12,c[2]+12]
    for i,m in enumerate(arp):
        e,tt=env(beat,.002,.18); f=note(m)
        add((np.sin(2*np.pi*f*tt)+.4*np.sin(2*np.pi*2*f*tt)+.15*np.sin(2*np.pi*3*f*tt))*e*.07,t+i*beat/2,pan=.3 if i%2 else -.3)
    for b in range(4):
        # kick
        e,tt=env(.35,.001,.12); fr=50+90*np.exp(-tt*30); kick=np.sin(2*np.pi*np.cumsum(fr)/SR)*e*.55
        if t>1.0: add(kick,t+b*beat)
        # clap on 2,4
        if b%2==1 and t>3.0:
            e,tt=env(.2,.001,.05); add(np.random.randn(len(tt))*e*.12,t+b*beat)
        # hats offbeat
        e,tt=env(.06,.001,.015); hn=np.random.randn(len(tt)); hn=np.diff(hn,prepend=0)
        add(hn*e*.05,t+b*beat+beat/2,pan=.4)
    t+=bar; k+=1
# transition sounds
SOFT = len(sys.argv) > 3 and sys.argv[3] == 'soft'
for tr in trans:
    if SOFT:
        # gentle chime: two soft bell tones + very low, airy swell
        for m, dt, g in ((88, 0.0, .10), (95, .07, .06)):
            e, tt = env(1.2, .004, .35); f = note(m)
            add((np.sin(2*np.pi*f*tt) + .25*np.sin(2*np.pi*2.01*f*tt)) * e * g, tr - .05 + dt, pan=-.2 if dt else .2)
        L = .6; tt = np.arange(int(L*SR))/SR; nz = np.random.randn(len(tt))
        air = np.convolve(nz, np.ones(120)/120, 'same')
        add(air * np.sin(np.pi*tt/L)**2 * .6, tr - .35)
    else:
        L=.7; tt=np.arange(int(L*SR))/SR; nz=np.random.randn(len(tt))
        shape=np.sin(np.pi*tt/L)**2
        sw=np.convolve(nz,np.ones(6)/6,'same')-np.convolve(nz,np.ones(40)/40,'same')
        add(sw*shape*.35,tr-.45)
# final hit
e,tt=env(2.5,.003,.9); add(sum(np.sin(2*np.pi*note(m)*tt) for m in [48,60,64,67,72])*e*.08,total-4.2)
# fade
fade=np.ones(n); fl=int(1.2*SR); fade[-fl:]=np.linspace(1,0,fl); fi=int(.3*SR); fade[:fi]=np.linspace(0,1,fi)
out*=fade[:,None]; out/=np.abs(out).max()*1.12
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
