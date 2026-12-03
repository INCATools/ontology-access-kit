.. _faq_troubleshooting:

FAQ: Troubleshooting
====================

Why do I get a "Error: No such option: -i" message
--------------------------------------------------

The :code:`--input` or :code:`-i` option must come *before* the subcommand name. This is because
the input option is one of the few options that are shared across *all* subcommands.
For example, you should write :code:`runoak -i my-ont.owl lexmatch -o results.sssom.tsv`

How do I get a BioPortal API key?
---------------------------------

See the instructions on :ref:`bioportal_implementation`.

My OBO Format file won't parse
------------------------------

The default parser used for obo files is :term:`Pronto`. Pronto strictly enforces obo format syntax rules, and
not all ontologies conform. To get around this, current best practice is to convert the obo to owl, and then
work with either owl or sqlite files. Guidance may change on this in the near future as we make this easier.

My OWL file takes too long to load
----------------------------------

By default, rdflib is used to parse OWL files (via :ref:`sparql_adapter`), and this is known to be slow. If fast loading is important, we
recommend you use sqlite that is converted from the OWL, via :ref:`sql_adapter`.

My cached SQLite ontology is out of date
----------------------------------------

OAK caches downloaded SQLite ontologies using pystow. To list cached files
and their modification dates, run:

.. code-block:: bash

    runoak cache-ls

To refresh the Cell Ontology for a command, put the global ``--caching``
option before the subcommand:

.. code-block:: bash

    runoak --caching refresh -i sqlite:obo:cl info CL:0000000

To remove old SQLite cache files, run ``runoak cache-clear --days-old 30``.
This removes files matching ``*.db*`` at the top level of the OAK cache
that were last modified more than 30 days ago. It can remove files for
multiple ontologies, including compressed database copies. The default
cutoff is 100 days. See :ref:`cache_control` for additional cache policies.

I don't understand the interface/method I want to use
------------------------------------------------------

We are always striving to improve the documentation.

Please `file an issue <https://github.com/INCATools/ontology-access-kit/issues>`_ and we
fill try and improve the documentation based on your feedback.
