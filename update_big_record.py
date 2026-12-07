import os, json
from caltechdata_api import caltechdata_edit
from caltechdata_api import caltechdata_write
from caltechdata_api import get_metadata
from datacite import DataCiteRESTClient, schema43
import datetime, requests, copy
from upload_files import upload_files

data_url = "https://data.caltech.edu/records/"

token = os.environ["RDMTOK"]
password = os.environ["DATACITE"]

d = DataCiteRESTClient(username="CALTECH.LIBRARY", password=password, prefix="10.14291")

record_id = '2ezry-sp877'

# Pull the existing record in the default InvenioRDM metadata format
existing = get_metadata(record_id)

# Only keep the parts of the record we can submit
metadata = {
    "metadata": existing["metadata"],
    "custom_fields": existing.get("custom_fields", {}),
    "access": existing["access"],
    "pids": existing["pids"],
}

# Add updated date
today = datetime.date.today().isoformat()
dates = metadata["metadata"].setdefault("dates", [])
updated = [dt for dt in dates if dt["type"]["id"] == "updated"]
if updated:
    for date in updated:
        date["date"] = today
else:
    dates.append({"date": today, "type": {"id": "updated"}})

doi = "10.14291/TCCON.GGG2020p1"

# Generate new license
lic_f = open("license-start.txt", "r")
lic_t = open("license-end.txt", "r")
lic = lic_f.read()

# Location where TCCON metadata application puts its files
metadata_path = "/var/www/tccon-metadata/"
# TCCON Site Info File Name
site_info_fname = "site_info.json"
site_file = open(metadata_path + site_info_fname, "r")
tccon_sites = json.load(site_file)

for site in tccon_sites:
    cite = tccon_sites[site]["data_reference"] + "\n\n"
    lic = lic + cite
lic = lic + lic_t.read()

outf = open("LICENSE.txt", "w")
outf.write(lic)
outf.close()

# Files to be uploaded
files = ["LICENSE.txt", "/data/tccon/3a-std-public/tccon.latest.public.tgz"]
production = True

file_links = upload_files(files, doi)

response = caltechdata_edit(
    record_id, metadata, token, [], production, publish=True, file_links=file_links
)
print(response)

# Get the DataCite version of the published record for the DOI update
datacite = get_metadata(record_id, schema="43", validate=False)

# Strip contributor emails
for c in datacite.get("contributors", []):
    if "contributorEmail" in c:
        c.pop("contributorEmail")
datacite.pop("publicationDate", None)

doi = d.update_doi(doi, datacite)

print(doi)
