export type EventCategory =
  | 'query'
  | 'fusion'
  | 'connector'
  | 'cache'
  | 'system';

export interface ActivityEvent {
  timestamp: string;
  category: EventCategory;
  type: string;
  message: string;
  metadata: Record<string, unknown>;
}

export interface RecentEventsResponse {
  events: ActivityEvent[];
}
