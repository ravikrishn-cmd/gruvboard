import { useEffect, useRef, useState } from "react";
import type { SSEEvents } from "@/types/events";

const RECONNECT_MS = 3000;

type Handlers = {
  [K in keyof SSEEvents]: (data: SSEEvents[K]) => void;
} & {
  /** Called on every (re)connect. Events sent while disconnected are lost, so refetch here. */
  onConnect: () => void;
};

export type ConnectionState = "connecting" | "connected" | "disconnected";

export function useEventStream(handlers: Handlers): ConnectionState {
  const [state, setState] = useState<ConnectionState>("connecting");
  const handlersRef = useRef(handlers);

  useEffect(() => {
    handlersRef.current = handlers;
  });

  useEffect(() => {
    let source: EventSource;
    let timer: ReturnType<typeof setTimeout> | undefined;

    function listen<K extends keyof SSEEvents>(type: K) {
      source.addEventListener(type, (event: MessageEvent<string>) => {
        try {
          const handler = handlersRef.current[type] as (data: SSEEvents[K]) => void;
          handler(JSON.parse(event.data));
        } catch (error) {
          console.error(`Bad ${type} event`, error);
        }
      });
    }

    function connect() {
      source = new EventSource("/api/events");
      source.onopen = () => {
        setState("connected");
        handlersRef.current.onConnect();
      };
      source.onerror = () => {
        source.close();
        setState("disconnected");
        timer = setTimeout(connect, RECONNECT_MS);
      };
      listen("health_update");
      listen("metrics_update");
      listen("service_state_change");
    }

    connect();
    return () => {
      clearTimeout(timer);
      source.close();
    };
  }, []);

  return state;
}
