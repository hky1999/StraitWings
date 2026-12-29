"""Run python -m tools.train from the root. Deterministic CPU training, no online data."""
import numpy as np
from src.flight import advance
from src.predict import CENTER, SCALE, OUTPUT, WEIGHTS


def dataset(rng, n):
    x = rng.uniform([52,-19,-11,0,0,0,0,0,-1,0,-4],
                    [155,19,21,1,68,40,1,1,1,1,6], (n,11)).astype('f')
    x[:,6:8] = np.round(x[:,6:8])
    x[:n//2,7] = 0
    x[:n//4,0] = rng.uniform(63,95,n//4)
    x[:n//4,1] *= .4
    x[:n//4,2] = rng.uniform(-1,12,n//4)
    x[:n//4,4] *= .2
    x[:n//4,8] *= .4
    x[n//2:3*n//4,5] = 0
    v, w, p, power, *config = x.T
    dz = 0
    for _ in range(80):
        v,w,p,power = advance(v,w,p,power,*config,.05,np)
        dz = dz + .05 * w
    return (x-CENTER)/SCALE, np.stack((dz,w,v-x[:,0]), axis=1)/OUTPUT


def train():
    rng = np.random.default_rng(5487)
    x,y = dataset(rng, 65536)
    test_x, test_y = dataset(rng, 4096)
    params = []
    for a,b in [(11,128),(128,128),(128,96),(96,3)]:
        params += [rng.normal(0, (1/a)**.5, (a,b)).astype('f'), np.zeros(b,'f')]
    m, s = [0]*8, [0]*8
    for epoch in range(40):
        for ix in rng.permutation(len(x)).reshape(-1,512):
            h = [x[ix]]
            for j in range(0,8,2):
                z = h[-1] @ params[j] + params[j+1]
                h.append(np.maximum(0.,z) if j < 6 else z)
            grad = (h[-1] - y[ix])/len(ix)
            for j in range(6,-1,-2):
                first = h[j//2]
                grads = first.T @ grad, grad.sum(0)
                if j:
                    grad = (grad @ params[j].T) * (first > 0)
                for k,g in enumerate(grads, j):
                    m[k] = .9*m[k] + .1*g
                    s[k] = .999*s[k] + .001*g*g
                    params[k] -= (.001 if epoch < 30 else .00025) * m[k] / (np.sqrt(s[k])+1e-8)
        if epoch % 5 == 4:
            pred = test_x
            for j in range(0,8,2):
                pred = pred @ params[j] + params[j+1]
                if j < 6:
                    pred = np.maximum(0.,pred)
            print(epoch+1,'MAE (m, m/s, m/s)', np.abs((pred-test_y)*OUTPUT).mean(0), flush=True)
    np.savez_compressed(WEIGHTS, *params)


if __name__ == '__main__':
    train()
