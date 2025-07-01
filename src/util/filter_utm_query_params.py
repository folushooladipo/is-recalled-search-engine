from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse

def filter_utm_query_params(url: str):

    parsed_url = urlparse(url)

    query_params = parse_qsl(parsed_url.query, keep_blank_values=True)

    non_utm_query_params = [(key, value) for key, value in query_params if not key.startswith("utm_")]

    new_query_string = urlencode(non_utm_query_params)

    new_url = urlunparse(parsed_url._replace(query=new_query_string))
    return new_url