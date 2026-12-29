import { useEffect, useRef, useState } from "react";
import type { SelectResponse } from "../api";
import styles from "./Inspector.module.css";

interface InspectorProps {
	result: SelectResponse | null;
	loading: boolean;
}

interface LookupLinkProps {
	href: string | null;
	children: string;
}

interface PlaybackState {
	url: string | null;
	isPlaying: boolean;
	isStarting: boolean;
	showError: boolean;
}

const STOPPED_PLAYBACK = {
	isPlaying: false,
	isStarting: false,
	showError: false,
};

function LookupLink({ href, children }: LookupLinkProps) {
	if (href === null) {
		return <>{children}</>;
	}
	return (
		<a href={href} target="_blank" rel="noopener noreferrer">
			{children}
		</a>
	);
}

interface SentenceLineProps {
	text: string;
	href: string | null;
}

function SentenceLine({ text, href }: SentenceLineProps) {
	return (
		<p className="inspector-sentence">
			<LookupLink href={href}>{text}</LookupLink>
		</p>
	);
}

interface SentenceAudioControlProps {
	playback: PlaybackState;
	onToggle: () => void;
}

function SentenceAudioControl({ playback, onToggle }: SentenceAudioControlProps) {
	return (
		<div className={styles["audio-controls"]}>
			<button type="button" className={styles["audio-toggle"]} disabled={playback.isStarting} aria-busy={playback.isStarting} onClick={onToggle}>
				{playback.isPlaying ? "Pause sentence" : "Listen sentence"}
			</button>
			{playback.showError ? (
				<p className={styles["audio-error"]} role="alert">
					Could not play audio.
				</p>
			) : null}
		</div>
	);
}

interface InspectorContentProps {
	result: SelectResponse | null;
	playback: PlaybackState;
	onTogglePlayback: () => void;
}

function InspectorContent({ result, playback, onTogglePlayback }: InspectorContentProps) {
	if (result === null) {
		return <p className={styles["inspector-idle"]}>Select a word</p>;
	}

	if (result.error !== null) {
		return (
			<>
				<h2 className={styles["inspector-word"]} dir={result.direction}>
					<LookupLink href={result.lookup_link}>{result.word_text}</LookupLink>
				</h2>
				<div className={styles["inspector-error"]} role="alert">
					<p>{result.error}</p>
				</div>
				<SentenceLine text={result.sentence_text} href={result.sentence_lookup_link} />
			</>
		);
	}

	if (result.gloss !== null) {
		return (
			<>
				<h2 className={styles["inspector-word"]} dir={result.direction}>
					<LookupLink href={result.lookup_link}>{result.gloss.surface}</LookupLink>
				</h2>
				<p className={styles["inspector-translation"]}>{result.gloss.translation}</p>
				<dl className={styles["inspector-details"]}>
					<dt>Lemma</dt>
					<dd>{result.gloss.lemma}</dd>
					<dt>Part of speech</dt>
					<dd>{result.gloss.pos}</dd>
					<dt>Pronunciation</dt>
					<dd>{result.gloss.pronunciation || "(no pronunciation)"}</dd>
				</dl>
				<SentenceLine text={result.sentence_text} href={result.sentence_lookup_link} />
				{result.audio_url !== null ? <SentenceAudioControl playback={playback} onToggle={onTogglePlayback} /> : null}
			</>
		);
	}

	return <p className={styles["inspector-idle"]}>{result.idle_text}</p>;
}

export default function Inspector({ result, loading }: InspectorProps) {
	const audioUrl = result !== null && result.gloss !== null ? result.audio_url : null;
	const audioRef = useRef<HTMLAudioElement | null>(null);
	const playRequestRef = useRef(0);
	const playbackActiveRef = useRef(false);
	const [playbackState, setPlaybackState] = useState<PlaybackState>({
		url: audioUrl,
		...STOPPED_PLAYBACK,
	});
	const playback: PlaybackState = playbackState.url === audioUrl ? playbackState : { url: audioUrl, ...STOPPED_PLAYBACK };

	useEffect(() => {
		const audio = audioRef.current;
		return () => {
			playRequestRef.current += 1;
			if (playbackActiveRef.current) {
				playbackActiveRef.current = false;
				audio?.pause();
			}
		};
	}, [audioUrl]);

	const handleTogglePlayback = () => {
		const audio = audioRef.current;
		if (audio === null || audioUrl === null || playback.isStarting) {
			return;
		}
		if (playback.isPlaying) {
			playRequestRef.current += 1;
			playbackActiveRef.current = false;
			audio.pause();
			setPlaybackState({ url: audioUrl, ...STOPPED_PLAYBACK });
			return;
		}
		const request = playRequestRef.current + 1;
		playRequestRef.current = request;
		playbackActiveRef.current = true;
		setPlaybackState({
			url: audioUrl,
			isPlaying: false,
			isStarting: true,
			showError: false,
		});
		let playPromise: Promise<void>;
		try {
			playPromise = audio.play();
		} catch {
			playbackActiveRef.current = false;
			setPlaybackState({ url: audioUrl, ...STOPPED_PLAYBACK, showError: true });
			return;
		}
		playPromise.then(
			() => {
				if (playRequestRef.current !== request) {
					return;
				}
				setPlaybackState({
					url: audioUrl,
					isPlaying: true,
					isStarting: false,
					showError: false,
				});
			},
			() => {
				if (playRequestRef.current !== request) {
					return;
				}
				playbackActiveRef.current = false;
				setPlaybackState({ url: audioUrl, ...STOPPED_PLAYBACK, showError: true });
			},
		);
	};

	const handleEnded = () => {
		playRequestRef.current += 1;
		playbackActiveRef.current = false;
		setPlaybackState({ url: audioUrl, ...STOPPED_PLAYBACK });
	};

	const handleAudioError = () => {
		playRequestRef.current += 1;
		playbackActiveRef.current = false;
		setPlaybackState({ url: audioUrl, ...STOPPED_PLAYBACK, showError: true });
	};

	return (
		<aside id="inspector" className={loading ? `${styles["inspector"]} ${styles["loading"]}` : styles["inspector"]}>
			<InspectorContent result={result} playback={playback} onTogglePlayback={handleTogglePlayback} />
			<audio ref={audioRef} src={audioUrl ?? undefined} onEnded={handleEnded} onError={handleAudioError} hidden>
				<track kind="captions" />
			</audio>
		</aside>
	);
}
