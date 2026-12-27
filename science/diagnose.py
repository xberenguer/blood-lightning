"""Secondary diagnostics on Flight 41, after the solution is frozen."""
import csv
import io
from pathlib import Path
import sys
import zipfile

import numpy as np
from telex import EXE, TABLE, read, linear, metrics

def write(name, columns, rows):
    with EXE.with_name(name).open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(columns.split())
        w.writerows(rows)

def run(path):
    t, y, alt, _, _ = read(path)
    with EXE.with_name('predictions.csv').open() as f:
        data = list(csv.DictReader(f))
    for key, expected in [('time', t), ('alt_m', alt), ('Ez_recorded_V_per_m', y)]:
        np.testing.assert_array_equal([float(r[key]) for r in data], expected)
    train = np.array([r['subset'] == 'training' for r in data])
    test = np.array([r['subset'] == 'test' for r in data])
    fixed = np.array([float(r['Blood-65']) for r in data])
    baseline = np.array([float(r['interpolation']) for r in data])
    band = (alt//1000).astype(int)
    part = []
    for b in range(1, 10):
        group = test & (band == b)
        keep = test & ~group
        errors = []
        for sel in (group, keep):
            errors.extend(metrics(p[sel], y[sel])[1] for p in [fixed, baseline])
        share = np.sum((fixed[group]-y[group])**2)/np.sum((fixed[test]-y[test])**2)
        part.append([b, group.sum(), y[group].mean(), fixed[group].mean(), share, *errors])
    write('bands.csv', 'band count observed_mean_V_m model_mean_V_m squared_error_share '
          'model_rmse_V_m interpolation_rmse_V_m other_model_rmse_V_m other_interpolation_rmse_V_m', part)
    print('Bands won by Blood', sum(r[5] < r[6] for r in part), 'of', len(part))
    for j in (7, 8):
        vals = [r[j] for r in part]
        print('Omit one band RMSE V/m', min(vals), max(vals))
    # Join by the measured time and confirm the vertical values line up exactly.
    with zipfile.ZipFile(path) as z:
        raw = z.read(TABLE)
    time, ez, ex, ey = np.loadtxt(io.BytesIO(raw), delimiter=',', skiprows=5, usecols=(0,1,2,3)).T
    assert (np.diff(time)>0).all()
    idx = np.searchsorted(time, t)
    np.testing.assert_array_equal(time[idx], t)
    np.testing.assert_array_equal(ez[idx], y)
    pred_t, x, u, v = np.loadtxt(EXE.with_name('vector-predictions.csv'), delimiter=',',skiprows=1).T
    np.testing.assert_array_equal(pred_t, t)
    np.testing.assert_array_equal(v, fixed)
    valid = (abs(ex[idx]) < 999999) & (abs(ey[idx]) < 999999)
    measure = test & valid
    horizontal = np.hypot(ex[idx], ey[idx])
    total = np.hypot(horizontal, y)
    h_est = np.hypot(x, u)
    total_est = np.hypot(h_est, v)
    rows = []
    samples = [t, alt]
    for name, obs, pred in [('magnitude', total, total_est), ('horizontal', horizontal, h_est)]:
        interp = linear(alt, obs, train & valid)
        samples.extend([obs, pred, interp])
        options = [('Blood-65', pred), ('interpolation', interp)]
        if name == 'magnitude':
            options.append(('Blood-vertical-only', abs(v)))
        for label, estimate in options:
            n, rms, obs_rms, mae, bias, rel, _, corr = metrics(estimate[measure], obs[measure])
            print(name, label, n, 'RMSE V/m', rms, 'relative RMS', rel, 'mean bias V/m', bias)
            rows.append([name,label,n,rms,obs_rms,mae,bias,rel,corr])
    write('magnitudes.csv','observable model n rmse_V_m observed_rms_V_m mae_V_m bias_V_m relative_rms correlation',rows)
    write('strength.csv','time alt_m observed_V_m model_V_m interp_V_m observed_horizontal_V_m model_horizontal_V_m interp_horizontal_V_m',
          np.array(samples).T[measure])

if __name__ == '__main__':
    run(Path(sys.argv[1]))
