'use client'

import * as d3 from 'd3'
import { useEffect, useRef, useState } from 'react'

interface GraphNodeData {
  id: string
  label: string
  country: string
  type: string
  partner_count: number
  available: boolean
  score: number
  tags: string[]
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
  data: GraphData | null
  onNodeClick: (nodeId: string, label: string) => void
  activeFilter: 'all' | 'producers' | 'available'
}

// D3 simulation types
interface SimNode extends d3.SimulationNodeDatum, GraphNodeData {}
interface SimLink extends d3.SimulationLinkDatum<SimNode> {
  linkType: string
  evidence?: string
}

interface TooltipState {
  x: number
  y: number
  node: GraphNodeData
}

const NODE_COLORS: Record<string, string> = {
  producer: '#009999',
  hidden_champion: '#009999',
  distributor: '#EF9F27',
  trader: '#EF9F27',
  competitor: '#E24B4A',
  exclusive_locked: '#E24B4A',
  unknown: '#64748b',
}

function nodeColor(type: string): string {
  return NODE_COLORS[type.toLowerCase()] ?? NODE_COLORS.unknown
}

function nodeRadius(partnerCount: number): number {
  return Math.max(10, 24 - partnerCount * 5)
}

export default function PartnerGraph({ data, onNodeClick, activeFilter }: PartnerGraphProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const svgRef = useRef<SVGSVGElement>(null)
  const [tooltip, setTooltip] = useState<TooltipState | null>(null)

  useEffect(() => {
    if (!svgRef.current || !containerRef.current) return

    const svg = d3.select(svgRef.current)
    svg.selectAll('*').remove()

    if (!data || data.nodes.length === 0) return

    // Filter nodes
    const visibleNodes = data.nodes.filter(n => {
      if (activeFilter === 'producers')
        return n.type === 'producer' || n.type === 'hidden_champion'
      if (activeFilter === 'available') return n.available
      return true
    })

    if (visibleNodes.length === 0) return

    // Only include edges where both endpoints are visible
    const visibleIds = new Set(visibleNodes.map(n => n.id))
    const visibleEdges = data.edges.filter(
      e => visibleIds.has(e.source) && visibleIds.has(e.target),
    )

    const { clientWidth: width, clientHeight: height } = containerRef.current

    // Clone nodes/edges so D3 can mutate them
    const simNodes: SimNode[] = visibleNodes.map(n => ({ ...n }))
    const simLinks: SimLink[] = visibleEdges.map(e => ({
      source: e.source,
      target: e.target,
      linkType: e.type,
      evidence: e.evidence,
    }))

    // Set up simulation
    const simulation = d3
      .forceSimulation<SimNode>(simNodes)
      .force(
        'link',
        d3
          .forceLink<SimNode, SimLink>(simLinks)
          .id(d => d.id)
          .distance(90),
      )
      .force('charge', d3.forceManyBody<SimNode>().strength(-280))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide<SimNode>(d => nodeRadius(d.partner_count) + 8))

    const g = svg.append('g')

    // Zoom
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.3, 3])
      .on('zoom', event => {
        g.attr('transform', event.transform)
      })
    svg.call(zoom)

    // Edges
    const link = g
      .append('g')
      .selectAll<SVGLineElement, SimLink>('line')
      .data(simLinks)
      .join('line')
      .attr('stroke', d => (d.linkType === 'competitor' ? '#E24B4A' : '#009999'))
      .attr('stroke-width', 1.5)
      .attr('stroke-dasharray', d => (d.linkType === 'competitor' ? '5,4' : 'none'))
      .attr('stroke-opacity', 0.45)

    // Node groups
    const node = g
      .append('g')
      .selectAll<SVGGElement, SimNode>('g')
      .data(simNodes)
      .join('g')
      .attr('cursor', 'pointer')
      .on('click', (_, d) => onNodeClick(d.id, d.label))
      .on('mouseenter', (event: MouseEvent, d) => {
        const rect = containerRef.current!.getBoundingClientRect()
        setTooltip({ x: event.clientX - rect.left, y: event.clientY - rect.top, node: d })
      })
      .on('mouseleave', () => setTooltip(null))

    // Drag
    const drag = d3
      .drag<SVGGElement, SimNode>()
      .on('start', (event, d) => {
        if (!event.active) simulation.alphaTarget(0.3).restart()
        d.fx = d.x
        d.fy = d.y
      })
      .on('drag', (event, d) => {
        d.fx = event.x
        d.fy = event.y
      })
      .on('end', (event, d) => {
        if (!event.active) simulation.alphaTarget(0)
        d.fx = null
        d.fy = null
      })
    node.call(drag)

    // Pulse ring for zero-partner nodes
    node
      .filter(d => d.partner_count === 0)
      .append('circle')
      .attr('r', d => nodeRadius(d.partner_count) + 8)
      .attr('fill', 'none')
      .attr('stroke', '#009999')
      .attr('stroke-width', 2)
      .attr('class', 'graph-pulse')

    // Main circle
    node
      .append('circle')
      .attr('r', d => nodeRadius(d.partner_count))
      .attr('fill', d => nodeColor(d.type))
      .attr('fill-opacity', 0.85)
      .attr('stroke', '#1e293b')
      .attr('stroke-width', 2)

    // "OPEN" text inside zero-partner nodes
    node
      .filter(d => d.partner_count === 0)
      .append('text')
      .attr('dy', '0.35em')
      .attr('text-anchor', 'middle')
      .attr('font-size', 8)
      .attr('font-weight', 'bold')
      .attr('fill', '#fff')
      .attr('pointer-events', 'none')
      .text('OPEN')

    // Node label below
    node
      .append('text')
      .attr('dy', d => nodeRadius(d.partner_count) + 16)
      .attr('text-anchor', 'middle')
      .attr('font-size', 12)
      .attr('font-weight', 600)
      .attr('fill', '#cbd5e1')
      .attr('pointer-events', 'none')
      .text(d => (d.label.length > 24 ? d.label.slice(0, 21) + '…' : d.label))

    // Tick
    simulation.on('tick', () => {
      link
        .attr('x1', d => (d.source as SimNode).x ?? 0)
        .attr('y1', d => (d.source as SimNode).y ?? 0)
        .attr('x2', d => (d.target as SimNode).x ?? 0)
        .attr('y2', d => (d.target as SimNode).y ?? 0)

      node.attr('transform', d => `translate(${d.x ?? 0},${d.y ?? 0})`)
    })

    return () => {
      simulation.stop()
    }
  }, [data, activeFilter, onNodeClick])

  const isEmpty = !data || data.nodes.length === 0

  return (
    <div ref={containerRef} className="relative h-full w-full">
      {isEmpty ? (
        <div className="flex h-full items-center justify-center">
          <div className="text-center">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-slate-700 bg-slate-800">
              <svg
                className="h-6 w-6 text-slate-500"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M7.5 21L3 16.5m0 0L7.5 12M3 16.5h13.5m0-13.5L21 7.5m0 0L16.5 12M21 7.5H7.5"
                />
              </svg>
            </div>
            <p className="text-sm text-slate-500">
              Search for a partner to see the network
            </p>
          </div>
        </div>
      ) : (
        <svg ref={svgRef} className="h-full w-full" />
      )}

      {tooltip && (
        <div
          className="pointer-events-none absolute z-10 max-w-[220px] rounded-lg border border-slate-700 bg-slate-900 p-3 text-xs shadow-xl"
          style={{ left: tooltip.x + 12, top: tooltip.y - 12 }}
        >
          <p className="font-semibold text-slate-100">{tooltip.node.label}</p>
          <p className="mt-0.5 text-slate-400">{tooltip.node.country}</p>
          <p className="mt-1 text-slate-400 capitalize">
            {tooltip.node.type.replace('_', ' ')} · score {tooltip.node.score}
          </p>
          <p className="mt-0.5 text-slate-500">
            {tooltip.node.partner_count === 0
              ? '✓ No known partners'
              : `${tooltip.node.partner_count} partner(s)`}
          </p>
          {tooltip.node.tags.length > 0 && (
            <p className="mt-1 text-evonik-teal">{tooltip.node.tags.join(', ')}</p>
          )}
        </div>
      )}
    </div>
  )
}
