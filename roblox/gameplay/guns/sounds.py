import numpy as np, wave
sr=44100; rng=np.random.default_rng(4)
def filt(x,lo,hi):
    f=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/sr)
    f*=1/(1+(q/hi)**4)**.5
    if lo: f*=(q/lo)**2/(1+(q/lo)**4)**.5
    return np.fft.irfft(f,len(x))
def save(n,x,pk=.9):
    x=x/np.abs(x).max()*pk; k=int(.008*sr); x[-k:]*=np.linspace(1,0,k)
    w=wave.open(n+'.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
T=lambda s: np.arange(int(sr*s))/sr
def noise(t): return rng.normal(size=len(t))
def click(t,at,f,d,amp,body=0.5):
    s=t-at; m=s>=0; e=np.where(m,np.exp(-np.clip(s,0,None)/d),0)
    return amp*e*(filt(noise(t),f*.5,f*2)*1.5+body*sum(np.sin(2*np.pi*f*r*s)/(i+1) for i,r in enumerate([1,1.53,2.31])))
# shot: crack + thump + forest echo
t=T(2.6)
crack=filt(noise(t),300,9000)*np.exp(-t/.03)*np.minimum(1,t/.0006)
boom=filt(noise(t),30,500)*np.exp(-t/.13)*3
thump=np.sin(2*np.pi*(48*t+32*.05*(1-np.exp(-t/.05))*2))*np.exp(-t/.14)*1.6
x=np.tanh((crack*2+boom+thump)*1.6)
tail=np.zeros_like(x)
for dl,g,hi in [(.11,.28,2500),(.23,.2,1700),(.39,.15,1200),(.62,.1,900),(.9,.06,700)]:
    n=int(dl*sr); tail[n:]+=filt(x,60,hi)[:-n]*g*1.6
rev=filt(noise(t),80,1100)*np.exp(-t/.55)*np.minimum(1,t/.08)*.35
save('shot',np.tanh((x+tail+rev)*1.0),.95)
t=T(.62); save('bolt',click(t,.01,1900,.018,.6)+click(t,.09,900,.03,.8)+filt(noise(t),1500,6000)*np.where((t>.09)&(t<.2),.12,0)+filt(noise(t),1500,6000)*np.where((t>.32)&(t<.42),.12,0)+click(t,.42,1100,.03,.9)+click(t,.5,2100,.02,.7),.6)
t=T(.35); save('mag_out',click(t,.01,1700,.015,.7)+filt(noise(t),900,4000)*np.where((t>.03)&(t<.16),.15,0)+click(t,.16,700,.03,.4),.5)
t=T(.35); save('mag_in',filt(noise(t),900,4000)*np.where(t<.08,.12,0)+click(t,.09,600,.04,1)+click(t,.12,1800,.02,.7),.6)
t=T(.12); save('empty',click(t,.005,2300,.012,1),.45)
t=T(.18); save('hit',np.sin(2*np.pi*620*t)*np.exp(-t/.03)+.5*click(t,0.001,1400,.012,1),.6)
