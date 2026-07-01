from setuptools import find_packages, setup

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

from geo_attendance import __version__ as version

setup(
    name="geo_attendance",
    version=version,
    description="Geo-Fencing Attendance for ERPNext and Frappe HR",
    author="Frappe",
    author_email="developers@frappe.io",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)
