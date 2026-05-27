import { Suspense } from 'react'
import PartnersClient from './PartnersClient'

export default function PartnersPage() {
  return (
    <Suspense fallback={<div className="p-8">Loading shortlist...</div>}>
      <PartnersClient />
    </Suspense>
  )
}
