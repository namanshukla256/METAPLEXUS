# Native arm64/amd64 EsViritu image built from conda-forge + bioconda
# Avoids QEMU emulation crashes (segfault in R/minimap2) on Apple Silicon
FROM condaforge/miniforge3:latest

RUN conda install -y -c conda-forge -c bioconda \
    esviritu=1.2.0 \
    minimap2 \
    samtools \
    fastp \
    seqkit \
    && conda clean -afy

# R dependencies for tax_profile and HTML report generation
RUN conda install -y -c conda-forge \
    r-base \
    r-htmltools \
    r-scales \
    r-reactable \
    r-magrittr \
    && conda clean -afy

ENV PATH="/opt/conda/bin:$PATH"

ENTRYPOINT []
CMD ["EsViritu"]
