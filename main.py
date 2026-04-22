import json
import sys
import xml.etree.ElementTree as ET

ns = {'txc': 'http://www.transxchange.org.uk/'}

def parse_line_name(root):
    return root.find('.//txc:LineName', ns).text

def parse_operating_dates(root):
    dates = root.find('.//txc:OperatingPeriod', ns)
    dateStart = dates.find('./txc:StartDate', ns)
    dateStart = dateStart.text if dateStart is not None else 'xxxx-xx-xx'
    dateEnd = dates.find('./txc:EndDate', ns)
    dateEnd = dateEnd.text if dateEnd is not None else 'xxxx-xx-xx'
    return (dateStart, dateEnd)

def parse_route_sections(root):
    routeSections = {}
    # ./TransXChange/RouteSections/[RouteSection]
    for rs in root.findall('.//txc:RouteSection', ns):
        routeLinks = {}
        for rl in rs.findall('./txc:RouteLink', ns):
            for m in rl.findall('.//txc:Mapping', ns):
                routeLink = []
                for l in m.findall('./txc:Location', ns):
                    lat = l.find('./txc:Latitude', ns).text
                    long = l.find('./txc:Longitude', ns).text
                    routeLink.append([float(long), float(lat)])
                routeLinks[rl.get('id')] = routeLink
        routeSections[rs.get('id')] = routeLinks
    return routeSections

def generate_geojson(lineName, routeSections):
    geojson = {}
    geojson['type'] = 'FeatureCollection'
    features = []
    for sectionId, links in routeSections.items():
        for linkId, link in links.items():
            feature = {}
            feature['type'] = 'Feature'
            feature['geometry'] = {}
            feature['geometry']['type'] = 'LineString'
            feature['geometry']['coordinates'] = link
            feature['properties'] = {}
            feature['properties']['line_name'] = lineName
            feature['properties']['route_section'] = sectionId
            feature['properties']['route_link'] = linkId
            features.append(feature)
    geojson['features'] = features
    return geojson

def dump_geojson(lineName, dateStart, dateEnd, geojson):
    j = json.dumps(geojson, indent=4)
    filename = lineName + '_' + dateStart + '_' + dateEnd + '.geojson'
    print ('Writing ' + filename)
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(j)


def main(xmlPath):
    print ('Reading ' + xmlPath + '...')
    try:
        tree = ET.parse(xmlPath)
        root = tree.getroot()
        print (' - Parsing line...')
        line = parse_line_name(root)
        print (' - Parsing route sections...')
        rs = parse_route_sections(root)
        print (' - Parsing operating dates...')
        dates = parse_operating_dates(root)
        print (' - Generating geojson...')
        gj = generate_geojson(line, rs)
        dump_geojson(line, dates[0], dates[1], gj)
    except Exception as e:
        print ('-- Failed ' + xmlPath)        


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print('Add xml file paths as supplementary arguments.')
        print('e.g. `python3 main.py busroute1.xml busroute2.xml ...')
        print('or')
        print('use `python3 main.py -listfile fileWithListOfXmls.txt` instead')
    else:
        if sys.argv[1] == "-listfile":
            xmls = []
            with open(sys.argv[2], 'r') as f:
                xmls = f.readlines()
            for x in xmls:
                main(x.rstrip('\n'))
        else:
            for i in range(1, len(sys.argv)):
                main(sys.argv[i])
