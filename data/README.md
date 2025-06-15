# Data

Same archive as energy ops forecast project: **Building Data Genome 2 v1.0**, https://zenodo.org/records/3887306 (doi 10.5281/zenodo.3887306), `buds-lab/building-data-genome-project-2-v1.0.zip`, md5 `44393dc4cf61e84dec105e955368c890` (= Zenodo's checksum), sha256 `50ef5178c5d4ce18b0d0480140e83349d1b058f10b4b1e59b9e8698a7b8e417b`. Licence: CC BY 4.0 (record), MIT (repository). Data paper: Miller et al., Scientific Data 7, 368 (2020), doi:10.1038/s41597-020-00712-x.

Not in this repo. Put (or symlink) the unzipped folder at `data/bdg2/`, or set `BDG2_DIR`. Files read: `data/meters/cleaned/electricity_cleaned.csv`, `data/weather/weather.csv`, `data/metadata/metadata.csv` (site list only, through the project-11 manifest).

* `manifests/site_split.json` - copied from energy ops forecast project, unchanged (sha256 `fc488c9dce1866cd7d4ee0696f959c5e3b5824f00642ff63c590783175b76af1`)
* `manifests/meters_p11.csv` - the project-11 meter manifest (source and exploratory meters)
* `manifests/meters_final.csv` - written by `study.py --group final` on the first read of the reserved sites
