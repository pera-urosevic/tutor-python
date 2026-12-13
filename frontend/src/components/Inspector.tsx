import type { SelectResponse } from "../api";

interface InspectorProps {
	result: SelectResponse | null;
	loading: boolean;
}

export default function Inspector({ result, loading }: InspectorProps) {
	return (
		<aside id="inspector" className={loading ? "inspector loading" : "inspector"}>
			{result === null ? (
				<p className="inspector-idle">Select a word</p>
			) : result.error !== null ? (
				<>
					<h2 className="inspector-word" dir={result.direction}>
						{result.lookup_link ? (
							<a href={result.lookup_link} target="_blank" rel="noopener noreferrer">
								{result.word_text}
							</a>
						) : (
							result.word_text
						)}
					</h2>
					<div className="inspector-error" role="alert">
						<p>{result.error}</p>
					</div>
					<p className="inspector-sentence">
						{result.sentence_lookup_link ? (
							<a href={result.sentence_lookup_link} target="_blank" rel="noopener noreferrer">
								{result.sentence_text}
							</a>
						) : (
							result.sentence_text
						)}
					</p>
				</>
			) : result.gloss !== null ? (
				<>
					<h2 className="inspector-word" dir={result.direction}>
						{result.lookup_link ? (
							<a href={result.lookup_link} target="_blank" rel="noopener noreferrer">
								{result.gloss.surface}
							</a>
						) : (
							result.gloss.surface
						)}
					</h2>
					<p className="inspector-translation">{result.gloss.translation}</p>
					<dl className="inspector-details">
						<dt>Lemma</dt>
						<dd>{result.gloss.lemma}</dd>
						<dt>Part of speech</dt>
						<dd>{result.gloss.pos}</dd>
						<dt>Pronunciation</dt>
						<dd>{result.gloss.pronunciation || "(no pronunciation)"}</dd>
					</dl>
					<p className="inspector-sentence">
						{result.sentence_lookup_link ? (
							<a href={result.sentence_lookup_link} target="_blank" rel="noopener noreferrer">
								{result.sentence_text}
							</a>
						) : (
							result.sentence_text
						)}
					</p>
				</>
			) : (
				<p className="inspector-idle">{result.idle_text}</p>
			)}
		</aside>
	);
}
