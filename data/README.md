# Data — real, small, hashed

Six objects, 2.1 MB in total, so a reader can reproduce every number in this repository
without network access. Nothing here is simulated at measurement time.

| File | What it is | Channels | Samples |
|---|---|---|---|
| `orbital/ISS.npz` | ISS state vectors from TLE 25544 + SGP4, 24 h at 10 s | X Y Z VX VY VZ (km, km/s) | 6 x 8641 |
| `orbital/GOES16.npz` | GEO satellite, TLE 41866 + SGP4, 24 h at 60 s | same | 6 x 1441 |
| `orbital/Moon.npz` | lunar orbit, 24 h | same | 6 x 1489 |
| `orbital/Parker.npz` | heliocentric orbit, 24 h | same | 6 x 2881 |
| `orbital/Voyager1.npz` | interstellar trajectory, 24 h | same | 6 x 1461 |
| `orbital/*_long.npz` | longer runs of the same trajectories | same | 6 x 2881-8641 |
| `omni2_2015_2024.npz` | NASA OMNI2 hourly records, 2015-2024 | Bz_GSM (nT), N_p (/cm3), V_sw (km/s), P_dyn (nPa) | 4 x 87672 |

Provenance: the trajectories were propagated by the parent repository
(`bekzodjhan/Bekzodjon-Teoriyasi`) from published TLEs; OMNI2 comes from
https://omniweb.gsfc.nasa.gov and is a public NASA product. The OMNI2 record has gaps
(0.0-0.9 % of hours per channel): the ledger masks them, prices the mask, and charges it
to every codec equally, so no sample is silently dropped.

Every file is pinned by SHA-256 in `experiments/bzt_ledger/results/inventory.json`, and a
test recomputes the hash from disk.
