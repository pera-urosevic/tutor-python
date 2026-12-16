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

function InspectorContent({ result }: { result: SelectResponse | null }) {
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
			</>
		);
	}

	return <p className={styles["inspector-idle"]}>{result.idle_text}</p>;
}

export default function Inspector({ result, loading }: InspectorProps) {
	return (
		<aside
			id="inspector"
			className={loading ? `${styles["inspector"]} ${styles["loading"]}` : styles["inspector"]}
		>
			<InspectorContent result={result} />
		</aside>
	);
}
