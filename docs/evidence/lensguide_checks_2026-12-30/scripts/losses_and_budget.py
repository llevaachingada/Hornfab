"""Closed-form numbers: wall losses in a flat channel, path debt, quarter-wave limits, corrugation slope. Air 20 C."""
import numpy as np
rho,mu,g,Pr,c,P0=1.204,1.813e-5,1.4,.708,343.2,101325.
def slit(f,h,L):                                            # exact low-reduced-frequency (Zwikker-Kosten) slit, returns dB over length L
    w=2*np.pi*f; F=lambda s:1-np.tanh(np.sqrt(1j)*s)/(np.sqrt(1j)*s); s=h/2*np.sqrt(w*rho/mu); r=rho/F(s); K=g*P0/(1+(g-1)*(1-F(s*np.sqrt(Pr)))); k=w*np.sqrt(r/K); return -20*np.log10(np.exp(1))*k.imag*L*np.sign(k.real)
print('wall loss, dB per 100 mm of channel (straight, smooth, rigid)'); print('  gap mm ',*['%8g kHz'%f for f in (1,4,10,16,20)])
for h in (1,2,3,5,7,10): print('  %5g  '%h,*['%12.2f'%abs(slit(f*1e3,h*1e-3,.1)) for f in (1,4,10,16,20)])
print('first cross mode of the gap, kHz (c/2h):',{h:round(c/2/h,1) for h in (5,7,8.5,10,12)})
print('path debt at the driver exit b*tan(theta/2), mm, and the frequency where it is a quarter wave')
for nm,b in (('1 in',12.7),('36 mm',18.),('1.5 in',19.05),('2 in',25.4)): print('  %-6s'%nm,' | '.join('%d deg: %.2f mm %.1f kHz'%(2*t,b*np.tan(np.radians(t/2)),c/4/(b*np.tan(np.radians(t/2)))) for t in (25,40,45,50,90)))
print('wall-side stretch of the gentle flat-to-cylinder horn = 1/cos(theta/2):',{2*t:'%.3f, slope %g deg'%(1/np.cos(np.radians(t/2)),t/2) for t in (25,40,50,60,90)})
print('second harmonic of a plane wave, % after 100 mm at 10 kHz fundamental, by rms level:',{L:round(float(100*(g+1)/(2*np.sqrt(2)*g*P0)*2*np.pi*1e4/c*.1*20e-6*10**(L/20)),2) for L in (120,130,140,150)})
print('vertical -6 dB beam of a flat 165 mm tall front, deg:',{f:round(float(2*np.degrees(np.arcsin(min(1,.603*c/(f*.165))))),1) for f in (2000,4000,8000,12700,16000)})
print('path debt formula int (b/2) sec^2(theta/2) dtheta against the exact flat paths of the conformal horn z = w + e^{bw}/b')
for b0,th,R in ((18,40,110),(18,46,140),(10,50,100),(10,90,100)):
    p0,t=b0*1e-3,np.radians(th); B=t/p0; q=np.linspace(np.log(.012)/B,np.log(R*1e-3*B)/B,20001); x=np.exp(B*q); wall=np.abs(1+x*np.exp(1j*t)); axis=1+x; ang=np.angle(1+x*np.exp(1j*t)); half=p0+x/B*np.sin(t)
    print('  half inlet %g mm, half angle %g: exact %.2f mm, formula %.2f mm'%(b0,th,1e3*np.trapezoid(axis-wall,q),1e3*(half[0]*np.tan(ang[0]/2)+np.trapezoid(half/2/np.cos(ang/2)**2,ang))))
