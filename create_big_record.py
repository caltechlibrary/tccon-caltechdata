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

# Pull the template record in the default InvenioRDM metadata format
template = get_metadata("aqbds-t4p06")

doi = "10.14291/TCCON.GGG2020p1"

# Only keep the parts of the record we can submit
metadata = {
    "metadata": template["metadata"],
    "custom_fields": template.get("custom_fields", {}),
    "access": template["access"],
    # External DOI managed by these scripts (not the CaltechDATA prefix)
    "pids": {"doi": {"identifier": doi, "provider": "external"}},
}
rdm = metadata["metadata"]

# The template's own DOI should not be carried over as an alternate identifier
rdm.pop("identifiers", None)
rdm["version"] = "GGG2020"
rdm["title"] = "2020.1 TCCON Data Release"
# Dates
today = datetime.date.today().isoformat()
rdm["dates"] = [
    {"date": today, "type": {"id": "updated"}},
    {"date": today, "type": {"id": "created"}},
]
rdm["publication_date"] = today

license_url = f"https://caltech2.osn.mghpcc.org/ini210004tommorrell/{site_doi}/LICENSE.txt"
rdm["rights"] = [{"title": {"en": "TCCON Data License"}, "link": license_url}]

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
community = "2dc56d1f-b31b-4b57-9e4a-835f751ae1e3"

file_links = upload_files(files, doi)

response = caltechdata_write(
    metadata,
    token,
    [],
    production,
    publish=True,
    file_links=file_links,
    community=community,
)

# Get the DataCite version of the published record for the DOI update
datacite = get_metadata(response, schema="43")

# Strip contributor emails
for c in datacite.get("contributors", []):
    if "contributorEmail" in c:
        c.pop("contributorEmail")
datacite.pop("publicationDate", None)

doi = d.update_doi(doi, datacite, data_url + str(response))

print(doi)
