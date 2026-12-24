"""Validate a .twb against Tableau's official 2026.1 schema. Usage: xsdcheck.py <twb> <schema_dir>"""
import os, sys
from lxml import etree
twb, sd = sys.argv[1], sys.argv[2]
raw = open(os.path.join(sd, "twb_2026.1.0.xsd"), encoding="utf-8").read()
raw = raw.replace('<xs:import namespace="http://www.tableausoftware.com/xml/user"/>',
                  '<xs:import namespace="http://www.tableausoftware.com/xml/user" schemaLocation="user_attributes.xsd"/>')
raw = raw.replace('<xs:import namespace="http://www.w3.org/XML/1998/namespace"/>',
                  '<xs:import namespace="http://www.w3.org/XML/1998/namespace" schemaLocation="xml_namespace.xsd"/>')
schema = etree.XMLSchema(etree.fromstring(raw.encode(), base_url=os.path.join(os.path.abspath(sd), "x.xsd")))
ok_legacy = ("explain-data", "dim-percentage", "measure-percentage")
schema.validate(etree.parse(twb))
errs = [f"line {e.line}: {e.message}" for e in schema.error_log if not any(s in e.message for s in ok_legacy)]
print("\n".join(errs[:30]) if errs else "schema ok"); print(len(errs), "errors")
