'use client'

import { useEffect, useMemo, useState } from 'react'
import {
  ComposableMap,
  Geographies,
  Geography,
  Marker,
  ZoomableGroup,
} from 'react-simple-maps'

const GEO_URL = 'https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json'
const DEFAULT_MAP_POSITION = {
  coordinates: [12, 18] as [number, number],
  zoom: 1,
}

const COUNTRY_COORDINATES: Record<string, [number, number]> = {
  ARGENTINA: [-63.6167, -38.4161],
  AUSTRALIA: [133.7751, -25.2744],
  AUSTRIA: [14.5501, 47.5162],
  BELGIUM: [4.4699, 50.5039],
  BRAZIL: [-51.9253, -14.235],
  BULGARIA: [25.4858, 42.7339],
  CANADA: [-106.3468, 56.1304],
  CHILE: [-71.543, -35.6751],
  CHINA: [104.1954, 35.8617],
  COLOMBIA: [-74.2973, 4.5709],
  'CZECH REPUBLIC': [15.473, 49.8175],
  DENMARK: [9.5018, 56.2639],
  EGYPT: [30.8025, 26.8206],
  FINLAND: [25.7482, 61.9241],
  FRANCE: [2.2137, 46.2276],
  GERMANY: [10.4515, 51.1657],
  GREECE: [21.8243, 39.0742],
  HUNGARY: [19.5033, 47.1625],
  INDIA: [78.9629, 20.5937],
  INDONESIA: [113.9213, -0.7893],
  IRELAND: [-7.6921, 53.1424],
  ISRAEL: [34.8516, 31.0461],
  ITALY: [12.5674, 41.8719],
  JAPAN: [138.2529, 36.2048],
  MALAYSIA: [101.9758, 4.2105],
  MEXICO: [-102.5528, 23.6345],
  NETHERLANDS: [5.2913, 52.1326],
  'NEW ZEALAND': [174.886, -40.9006],
  NORWAY: [8.4689, 60.472],
  POLAND: [19.1451, 51.9194],
  PORTUGAL: [-8.2245, 39.3999],
  ROMANIA: [24.9668, 45.9432],
  RUSSIA: [105.3188, 61.524],
  'RUSSIAN FEDERATION': [105.3188, 61.524],
  'SAUDI ARABIA': [45.0792, 23.8859],
  SINGAPORE: [103.8198, 1.3521],
  'SOUTH AFRICA': [22.9375, -30.5595],
  'SOUTH KOREA': [127.7669, 35.9078],
  SPAIN: [-3.7492, 40.4637],
  SWEDEN: [18.6435, 60.1282],
  SWITZERLAND: [8.2275, 46.8182],
  THAILAND: [100.9925, 15.87],
  TURKEY: [35.2433, 38.9637],
  UKRAINE: [31.1656, 48.3794],
  'UNITED ARAB EMIRATES': [53.8478, 23.4241],
  'UNITED KINGDOM': [-3.436, 55.3781],
  'UNITED STATES': [-95.7129, 37.0902],
  USA: [-95.7129, 37.0902],
  VIETNAM: [108.2772, 14.0583],
}

interface GraphNodeData {
  id: string
  label: string
  name?: string
  country?: string
  type?: string
  company_type?: string
  partner_count?: number
  partnership_count?: number
  available?: boolean
  score?: number
  tags?: string[]
  lat?: number | null
  lng?: number | null
  website_url?: string | null
  product_url?: string | null
  product_local_name?: string | null
  exclusivity_candidate?: boolean | null
  production_capacity_tons_year?: number | null
}

interface GraphEdgeData {
  source: string
  target: string
  type: string
  evidence?: string
}

interface GraphData {
  nodes: GraphNodeData[]
  edges: GraphEdgeData[]
}

interface PartnerGraphProps {
  graphData: GraphData | null
  onNodeClick: (node: GraphNodeData) => void
  filters: {
    showProducers: boolean
    showAvailable: boolean
  }
}

type MapFilter = 'all' | 'producers' | 'available'
type MappableNode = GraphNodeData & {
  markerLng: number
  markerLat: number
  markerRadius: number
}

function companyName(node: GraphNodeData) {
  return node.label || node.name || node.id
}

function companyType(node: GraphNodeData) {
  return node.company_type || node.type || 'unknown'
}

function partnershipCount(node: GraphNodeData) {
  return node.partnership_count ?? node.partner_count ?? 0
}

function isProducer(node: GraphNodeData) {
  return ['producer', 'hidden_champion'].includes(companyType(node).toLowerCase())
}

function scoreValue(node: GraphNodeData) {
  return Math.max(0, Math.min(100, node.score ?? 0))
}

function countryCoordinates(country?: string): [number, number] | null {
  if (!country) return null
  return COUNTRY_COORDINATES[country.trim().toUpperCase()] ?? null
}

function markerRadius(node: GraphNodeData) {
  const count = partnershipCount(node)
  if (count === 0) return 12
  if (count <= 2) return 9
  if (count <= 5) return 7
  return 5
}

function markerColor(node: GraphNodeData) {
  const type = companyType(node).toLowerCase()
  if (type === 'hidden_champion') return '#F5A623'
  if (type === 'producer') return '#8B2BE2'
  if (type === 'distributor') return '#00BCD4'
  return '#888'
}

function markerCoordinates(node: GraphNodeData): [number, number] | null {
  if (typeof node.lat === 'number' && typeof node.lng === 'number') {
    return [node.lng, node.lat]
  }
  return countryCoordinates(node.country)
}

function spreadCoordinate([lng, lat]: [number, number], index: number): [number, number] {
  return [lng + index * 2.5, lat + index * 1.5]
}

function clampZoom(zoom: number) {
  return Math.max(1, Math.min(8, zoom))
}

export default function PartnerGraph({ graphData, onNodeClick, filters }: PartnerGraphProps) {
  const initialFilter: MapFilter = filters.showAvailable
    ? 'available'
    : filters.showProducers
      ? 'producers'
      : 'all'
  const [activeFilter, setActiveFilter] = useState<MapFilter>(initialFilter)
  const [selectedNode, setSelectedNode] = useState<GraphNodeData | null>(null)
  const [position, setPosition] = useState(DEFAULT_MAP_POSITION)

  useEffect(() => {
    setActiveFilter(initialFilter)
  }, [initialFilter])

  const mappableNodes = useMemo(() => {
    const countryCounts = new Map<string, number>()

    return (graphData?.nodes ?? []).flatMap(node => {
      const coordinates = markerCoordinates(node)
      if (!coordinates) return []

      const countryKey = node.country?.trim().toUpperCase() || `${coordinates[0]},${coordinates[1]}`
      const countryIndex = countryCounts.get(countryKey) ?? 0
      countryCounts.set(countryKey, countryIndex + 1)
      const [markerLng, markerLat] = spreadCoordinate(coordinates, countryIndex)

      return [{
        ...node,
        markerLng,
        markerLat,
        markerRadius: markerRadius(node),
      }]
    })
  }, [graphData])

  const counts = useMemo(
    () => ({
      all: mappableNodes.length,
      producers: mappableNodes.filter(isProducer).length,
      available: mappableNodes.filter(node => node.available).length,
    }),
    [mappableNodes],
  )

  const visibleNodes = useMemo(() => {
    if (activeFilter === 'producers') return mappableNodes.filter(isProducer)
    if (activeFilter === 'available') return mappableNodes.filter(node => node.available)
    return mappableNodes
  }, [activeFilter, mappableNodes])

  const handleMarkerClick = (node: GraphNodeData) => {
    setSelectedNode(node)
    onNodeClick(node)
    window.dispatchEvent(new CustomEvent('nodeSelected', { detail: node }))
  }

  const zoomIn = () => {
    setPosition(prev => ({ ...prev, zoom: clampZoom(prev.zoom * 1.5) }))
  }

  const zoomOut = () => {
    setPosition(prev => ({ ...prev, zoom: clampZoom(prev.zoom / 1.5) }))
  }

  const resetMap = () => {
    setPosition(DEFAULT_MAP_POSITION)
  }

  return (
    <div className="relative h-full w-full overflow-hidden bg-slate-950">
      <div className="absolute left-3 top-3 z-20 flex flex-wrap gap-2">
        {[
          ['all', `All (${counts.all})`],
          ['producers', `Producers (${counts.producers})`],
          ['available', `Open Partners (${counts.available})`],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveFilter(key as MapFilter)}
            className={`rounded-md border px-3 py-1.5 text-xs font-medium transition-colors ${
              activeFilter === key
                ? 'border-evonik-purple bg-evonik-purple text-white'
                : 'border-slate-700 bg-slate-900/90 text-slate-300 hover:border-evonik-purple/70'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="absolute right-3 top-3 z-20 flex overflow-hidden rounded-md border border-slate-700 bg-slate-900/90 shadow-lg">
        <button
          type="button"
          onClick={zoomIn}
          className="h-8 w-8 border-r border-slate-700 text-sm font-semibold text-slate-200 hover:bg-slate-800"
          aria-label="Zoom in"
        >
          +
        </button>
        <button
          type="button"
          onClick={zoomOut}
          className="h-8 w-8 border-r border-slate-700 text-sm font-semibold text-slate-200 hover:bg-slate-800"
          aria-label="Zoom out"
        >
          -
        </button>
        <button
          type="button"
          onClick={resetMap}
          className="h-8 px-3 text-xs font-medium text-slate-200 hover:bg-slate-800"
        >
          Reset
        </button>
      </div>

      {mappableNodes.length === 0 ? (
        <div className="flex h-full items-center justify-center px-6 text-center">
          <p className="text-sm text-slate-500">
            No company coordinates available for this search yet.
          </p>
        </div>
      ) : (
        <ComposableMap
          projection="geoEqualEarth"
          projectionConfig={{ scale: 160 }}
          className="h-full w-full"
        >
          <ZoomableGroup
            center={position.coordinates}
            zoom={position.zoom}
            minZoom={1}
            maxZoom={8}
            onMoveEnd={nextPosition => setPosition(nextPosition)}
          >
            <Geographies geography={GEO_URL}>
              {({ geographies }) =>
                geographies.map(geo => (
                  <Geography
                    key={geo.rsmKey}
                    geography={geo}
                    fill="#172033"
                    stroke="#334155"
                    strokeWidth={0.5}
                    style={{
                      default: { outline: 'none' },
                      hover: { fill: '#1f2b44', outline: 'none' },
                      pressed: { outline: 'none' },
                    }}
                  />
                ))
              }
            </Geographies>

            {visibleNodes.map(node => {
              const type = companyType(node).toLowerCase()
              const isHiddenChampion = type === 'hidden_champion'
              const name = companyName(node)
              const knownPartnerships = partnershipCount(node)
              return (
                <Marker
                  key={`${node.id}-${node.markerLng}-${node.markerLat}`}
                  coordinates={[node.markerLng, node.markerLat]}
                >
                  <g
                    className="cursor-pointer"
                    onClick={() => handleMarkerClick(node)}
                    aria-label={name}
                  >
                    <title>{name}</title>
                    {isHiddenChampion && (
                      <circle
                        r={node.markerRadius + 5}
                        fill="none"
                        stroke="#F5A623"
                        strokeWidth={2}
                        className="map-marker-pulse"
                      />
                    )}
                    <circle
                      r={node.markerRadius}
                      fill={markerColor(node)}
                      stroke={knownPartnerships <= 2 ? '#22C55E' : '#ffffff'}
                      strokeWidth={knownPartnerships <= 2 ? 2.5 : 1}
                      opacity={0.92}
                    />
                  </g>
                </Marker>
              )
            })}
          </ZoomableGroup>
        </ComposableMap>
      )}

      {selectedNode && (
        <aside className="absolute bottom-0 right-0 top-0 z-30 w-80 border-l border-slate-800 bg-slate-950/95 p-5 shadow-2xl">
          <button
            type="button"
            onClick={() => setSelectedNode(null)}
            className="absolute right-3 top-3 rounded-md border border-slate-700 px-2 py-1 text-xs text-slate-300 hover:border-slate-500"
          >
            Close
          </button>

          <div className="pr-12">
            <h3 className="text-xl font-semibold leading-tight text-slate-100">
              {companyName(selectedNode)}
            </h3>
            <div className="mt-3 flex flex-wrap gap-2">
              <span className="rounded bg-slate-800 px-2 py-1 text-xs text-slate-300">
                {selectedNode.country || 'Unknown country'}
              </span>
              <span className="rounded bg-evonik-purple/20 px-2 py-1 text-xs capitalize text-evonik-purple">
                {companyType(selectedNode).replaceAll('_', ' ')}
              </span>
              {partnershipCount(selectedNode) <= 2 && (
                <span className="rounded bg-emerald-500/20 px-2 py-1 text-xs font-semibold text-emerald-300">
                  EXCLUSIVE CANDIDATE
                </span>
              )}
            </div>
          </div>

          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
              <span>Score</span>
              <span>{scoreValue(selectedNode)}/100</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-evonik-purple"
                style={{ width: `${scoreValue(selectedNode)}%` }}
              />
            </div>
          </div>

          <dl className="mt-6 space-y-3 text-sm">
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Product on their site
              </dt>
              <dd className="mt-1 text-slate-200">
                {selectedNode.product_local_name || 'Not specified'}
              </dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-500">
                Known partnerships
              </dt>
              <dd className="mt-1 text-slate-200">{partnershipCount(selectedNode)}</dd>
            </div>
            {selectedNode.production_capacity_tons_year != null && (
              <div>
                <dt className="text-xs uppercase tracking-wide text-slate-500">
                  Capacity
                </dt>
                <dd className="mt-1 text-slate-200">
                  {selectedNode.production_capacity_tons_year.toLocaleString()} tons/year
                </dd>
              </div>
            )}
          </dl>

          <div className="mt-6 flex flex-col gap-2">
            {selectedNode.website_url ? (
              <a
                href={selectedNode.website_url}
                target="_blank"
                rel="noreferrer"
                className="rounded-md bg-evonik-purple px-3 py-2 text-center text-sm font-semibold text-white hover:opacity-90"
              >
                Visit Website
              </a>
            ) : (
              <button
                type="button"
                disabled
                className="cursor-not-allowed rounded-md bg-slate-800 px-3 py-2 text-center text-sm font-semibold text-slate-500"
              >
                No website on record
              </button>
            )}
            {selectedNode.product_url && (
              <a
                href={selectedNode.product_url}
                target="_blank"
                rel="noreferrer"
                className="rounded-md border border-slate-700 px-3 py-2 text-center text-sm font-semibold text-slate-200 hover:border-evonik-purple"
              >
                View Product Page
              </a>
            )}
          </div>
        </aside>
      )}

      <style>{`
        @keyframes map-marker-pulse {
          0% {
            opacity: 0.9;
            transform: scale(0.7);
          }
          100% {
            opacity: 0;
            transform: scale(1.9);
          }
        }
        .map-marker-pulse {
          animation: map-marker-pulse 1.6s ease-out infinite;
          transform-box: fill-box;
          transform-origin: center;
        }
      `}</style>
    </div>
  )
}
