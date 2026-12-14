import { useCallback, useMemo, useRef } from "react";

export interface SequenceGuard {
	/** Start a new request and return the sequence that identifies it. */
	next: () => number;
	/** True when a newer request has started since `sequence` was issued. */
	isStale: (sequence: number) => boolean;
}

/**
 * Owns the "ignore this response if a newer request started" sequence counter
 * shared by async request flows.
 */
export function useSequenceGuard(): SequenceGuard {
	const sequenceRef = useRef(0);

	const next = useCallback(() => {
		sequenceRef.current += 1;
		return sequenceRef.current;
	}, []);

	const isStale = useCallback((sequence: number) => sequence !== sequenceRef.current, []);

	return useMemo(() => ({ next, isStale }), [next, isStale]);
}
