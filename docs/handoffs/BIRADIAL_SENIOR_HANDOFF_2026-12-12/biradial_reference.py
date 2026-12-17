"""Independent geometry reference/diagnostics, not a HornFab generator or solver.
Units mm, angles radians except explicit *_deg. Requires numpy, scipy.
Run: python biradial_reference.py --self-test
      python biradial_reference.py --design path/to/design.json
"""
import argparse, json
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import brentq


def power_profile(z, a, b, end_radius, L, n):
    """General power-series meridian; signed coefficient allowed in local frame."""
    z = np.asarray(z, float)
    if L <= 0 or n <= 1 or np.any((z < 0) | (z > L)):
        raise ValueError('invalid domain')
    c = (end_radius-a-b*L)/L**n
    return a+b*z+c*z**n, b+n*c*z**(n-1), c


def rotate_meridian(y, z, pivot, phi):
    """Sweep local (0,y,z) about Y axis through (0,0,-pivot).
    This is the elementary surface-of-revolution patch, NOT the complete patent.
    Broadcast arrays as needed. Intersect/trim against the other wall in CAD/GRID.
    """
    y,z,phi = np.broadcast_arrays(y,z,phi)
    return np.stack(((z+pivot)*np.sin(phi),y,(z+pivot)*np.cos(phi)-pivot),axis=-1)


def spiral_meridian(theta, radius0, k, theta0=0., rotation=0.):
    """Generic logarithmic spiral, not Crowe's proprietary ES equation."""
    t=np.asarray(theta,float); r=radius0*np.exp(k*(t-theta0))
    return np.stack((r*np.cos(t+rotation),r*np.sin(t+rotation)),axis=-1)


def sector_height(s, r, alpha, S0, m):
    """Ideal cylindrical construction wavefront area, excluding end/corner corrections."""
    s,r=np.broadcast_arrays(s,r)
    if np.any(r<=0) or alpha<=0 or S0<=0: raise ValueError('invalid sector')
    return S0*np.exp(m*s)/(r*alpha)


def slope_blend(z, r0, r1, m0, m1, L, n=4001):
    """Monotone-slope C1 radius transition via beta-like logistic slope ramp.
    Exists only if endpoint average slope lies strictly between endpoint slopes.
    Not C2 at joins by default; explicitly check curvature before promotion.
    Useful as a diagnostic alternative, not a drop-in production change.
    """
    z=np.asarray(z,float)
    if L<=0 or np.any((z<0)|(z>L)): raise ValueError('domain')
    avg=(r1-r0)/L
    if not min(m0,m1)<avg<max(m0,m1):
        raise ValueError('monotone-slope bridge impossible for these endpoints')
    t=np.linspace(0,1,n); q=(avg-m0)/(m1-m0)
    # ramp t**p has integral 1/(p+1); endpoint slopes exact analytically
    p=1/q-1
    u=z/L
    r=r0+L*(m0*u+(m1-m0)*u**(p+1)/(p+1))
    slope=m0+(m1-m0)*u**p
    return r,slope,p


def hermite_diagnostic(points, blend_mm=25):
    """Reconstruct saved [z,r,angle_deg] anchors as a Hermite diagnostic.
    Does not claim exact equality to the pinned mesher B-spline surface.
    """
    a=np.asarray(points,float); z,r,angle=a.T
    if np.any(np.diff(z)<=0): raise ValueError('nonmonotone axial anchors')
    f=CubicHermiteSpline(z,r,np.tan(np.deg2rad(angle)))
    x=np.linspace(z[0],min(z[-1],blend_mm),3001)
    slope=f(x,1); wall=np.rad2deg(np.arctan(slope)); k=f(x,2)/(1+slope*slope)**1.5
    i=int(np.argmax(wall)); avg=(float(f(x[-1]))-r[0])/(x[-1]-x[0]); end=float(slope[-1]); start=float(slope[0]);
    return {'peak_wall_deg':float(wall[i]),'peak_at_mm':float(x[i]),'end_wall_deg':float(wall[-1]),'overshoot_deg':float(wall[i]-wall[-1]),'min_radius_mm':float(f(x).min()),'max_abs_curvature_per_mm':float(np.abs(k).max()),'mean_slope':avg,'endpoint_slopes':[start,end],'monotone_slope_bridge_possible':bool(min(start,end)<avg<max(start,end))}


def self_test():
    r,m,c=power_profile(np.array([0.,815.1]),24.4,np.tan(np.deg2rad(18)),390,815.1,4)
    assert np.allclose(r,[24.4,390]) and c>0
    q=rotate_meridian(5.,10.,20.,np.array([0.,.4,.8])); assert np.allclose(np.hypot(q[:,0],q[:,2]+20),30)
    r,m,p=slope_blend(np.array([0.,25.]),18,28,0.05,.7,25); assert np.allclose(r,[18,28]) and np.allclose(m,[.05,.7])
    try: slope_blend(np.array([0.,25.]),18,40,.03,.7,25)
    except ValueError: pass
    else: raise AssertionError('impossible endpoint bridge not rejected')
    assert np.allclose(sector_height([0,0],[10,20],1.,100,0),[10,5])
    print('PASS: independent mathematical smoke tests (not acoustic/mesh validation)')

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--self-test',action='store_true'); ap.add_argument('--design'); a=ap.parse_args()
    if a.self_test: self_test()
    if a.design:
        d=json.load(open(a.design,encoding='utf-8')); p=d.get('params',d.get('profile',d));
        print(json.dumps({k:hermite_diagnostic(p[k]['points']) for k in ('profileH','profileV')},indent=2))
