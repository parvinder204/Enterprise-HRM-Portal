from fastapi import APIRouter

from app.api.v1.endpoints import (admin, analytics, attendance, auth, employees, leaves, organization, projects,
                                  tasks, teams,
                                  messaging, notifications, realtime,
                                  performance, reports,
                                  documents, announcements,
                                  calendar, dashboard,
                                  employee_csv)

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(admin.router)
router.include_router(organization.router)
router.include_router(employee_csv.router)
router.include_router(employees.router)
router.include_router(attendance.router)
router.include_router(leaves.router)
router.include_router(teams.router)
router.include_router(projects.router)
router.include_router(tasks.router)
router.include_router(analytics.router)
router.include_router(messaging.router)
router.include_router(notifications.router)
router.include_router(realtime.router)
router.include_router(performance.router)
router.include_router(reports.router)
router.include_router(documents.router)
router.include_router(announcements.router)
router.include_router(calendar.router)
router.include_router(dashboard.router)
