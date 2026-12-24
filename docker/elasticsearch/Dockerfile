FROM elasticsearch:8.19.4
# Splits text into words for languages without spaces, such as Chinese, Japanese and Thai.
RUN bin/elasticsearch-plugin install --batch analysis-icu
