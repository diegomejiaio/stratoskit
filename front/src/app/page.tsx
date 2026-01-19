'use client'

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useAuthState, useUserRole } from "@/hooks"
import { env } from "@/lib/env"

export default function Home() {
  const auth = useAuthState()
  const { role, isMaster } = useUserRole()

  if (!auth.isLoaded) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    )
  }

  return (
    <div className="container py-10">
      <div className="flex flex-col gap-8">
        {/* Header */}
        <div className="flex flex-col gap-2">
          <h1 className="text-3xl font-bold">{env.appName}</h1>
          <p className="text-muted-foreground">
            Multi-tenant SaaS Application Template
          </p>
        </div>

        {/* Auth Status Card */}
        <Card>
          <CardHeader>
            <CardTitle>Authentication Status</CardTitle>
            <CardDescription>
              Current user authentication state
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {auth.isSignedIn ? (
              <div className="space-y-2">
                <p><strong>Status:</strong> Authenticated</p>
                <p><strong>User ID:</strong> {auth.userId}</p>
                <p><strong>Tenant ID:</strong> {auth.orgId}</p>
                <p><strong>Role:</strong> {role}</p>
                {isMaster && (
                  <p className="text-sm text-primary">
                    You have Master access to all tenants
                  </p>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                <p className="text-muted-foreground">Not authenticated</p>
                <Button>Sign In</Button>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Features Card */}
        <Card>
          <CardHeader>
            <CardTitle>Template Features</CardTitle>
            <CardDescription>
              This template includes the following features
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc list-inside space-y-2 text-muted-foreground">
              <li>Multi-tenant architecture with Clerk authentication</li>
              <li>Role-based access control (Master, Admin, Member)</li>
              <li>DEV_MODE for local development without Clerk</li>
              <li>TanStack Query for data fetching</li>
              <li>shadcn/ui component library</li>
              <li>Dark/Light theme support</li>
              <li>FastAPI backend with async MongoDB (Motor)</li>
              <li>Azure infrastructure (Container Apps, Cosmos DB, Queue)</li>
            </ul>
          </CardContent>
        </Card>

        {/* Environment Info */}
        <Card>
          <CardHeader>
            <CardTitle>Environment</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <p><strong>DEV_MODE:</strong> {env.devMode ? 'Enabled' : 'Disabled'}</p>
            <p><strong>Auth Enabled:</strong> {env.authEnabled ? 'Yes' : 'No'}</p>
            <p><strong>API URL:</strong> {env.apiUrl || '(not configured)'}</p>
            <p><strong>Version:</strong> {env.appVersion}</p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
