from setuptools import setup, find_packages

version = '0.1.0'

setup(
    name='ckanext-rewi_schemas',
    version=version,
    description="Metadata schemas for the REWI Research Database",
    long_description="""
    ckanext-scheming dataset schemas for the REWI Research Database CKAN
    instance. This package ships schema definitions only -- it registers no
    CKAN plugin of its own. The schemas are consumed by scheming_datasets,
    which is pointed at them via the scheming.dataset_schemas config option.
    """,
    classifiers=[],
    keywords='ckan scheming rewi',
    author='REWI',
    author_email='awilk@rewi.org',
    url='https://github.com/rewi/ckanext-rewi_schemas',
    license='AGPL',
    packages=find_packages(exclude=['tests']),
    namespace_packages=['ckanext'],
    include_package_data=True,
    package_data={'ckanext.rewi_schemas': ['schemas/*.json']},
    zip_safe=False,
    install_requires=[],
)
