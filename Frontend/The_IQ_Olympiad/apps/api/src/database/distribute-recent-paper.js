import { readFileSync } from 'node:fs';
import { basename } from 'node:path';
import mongoose from 'mongoose';

const paperPath = 'd:/main_IQ_Olympiad/AI_pipeline/output_papers/paper_0e54f8f00bfc49ac9cf0a3f1.json';
const paper = JSON.parse(readFileSync(paperPath, 'utf8'));

async function main() {
  await mongoose.connect('mongodb://127.0.0.1:27017/the_iq_olympiad');
  const db = mongoose.connection.db;
  const questionsColl = db.collection('questions');
  const papersColl = db.collection('generated_exam_papers');

  console.log('Connected to MongoDB. Processing paper:', paper.paper_id);
  const questionIds = [];

  for (const q of paper.questions) {
    const externalId = q.question_id;

    const options = Object.entries(q.options || {})
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([id, text]) => ({ id, text: String(text) }));

    const correctLetter = (q.correct_answer || '').trim().toUpperCase();
    const correctOptionIds = [correctLetter];

    let diagramUrl = null;
    if (q.diagram && q.diagram.file_path) {
      const fileName = basename(q.diagram.file_path);
      diagramUrl = '/static/diagrams/' + fileName;
    }

    const doc = {
      externalId,
      questionText: q.question,
      questionType: 'MCQ',
      options,
      correctOptionIds,
      cognitiveDomain: q.section?.toUpperCase(),
      difficulty: q.difficulty?.toUpperCase() || 'MEDIUM',
      marks: q.marks || 2,
      explanation: q.verification || '',
      diagramUrl,
      diagramAltText: (q.diagram && (q.diagram.alt_text || q.diagram.description)) || null,
      status: 'APPROVED',
      generation: {
        source: 'AI',
        model: (q.generation && q.generation.generator_model) || 'gemini-3.6-flash',
        promptVersion: 'ai-engine-v1',
        generatedAt: new Date()
      },
      updatedAt: new Date()
    };

    const res = await questionsColl.findOneAndUpdate(
      { externalId },
      { $set: doc, $setOnInsert: { createdAt: new Date() } },
      { upsert: true, returnDocument: 'after' }
    );

    const docId = res?._id?.toString() || res?.value?._id?.toString();
    if (docId) {
      questionIds.push(docId);
    }
  }

  // Unset previous distributed papers
  await papersColl.updateMany(
    { status: 'distributed' },
    { $set: { status: 'generated' }, $unset: { distributedAt: 1 } }
  );

  // Upsert current paper as distributed
  await papersColl.findOneAndUpdate(
    { aiPaperId: paper.paper_id },
    {
      $set: {
        aiPaperId: paper.paper_id,
        title: paper.title,
        totalQuestions: paper.total_questions,
        totalMarks: paper.total_marks || (paper.total_questions * 2),
        durationMinutes: paper.duration_minutes || 90,
        sectionCounts: { THINK: 10, ANALYSE: 10, SOLVE: 10, DECIDE: 10, CREATE: 10 },
        validationStatus: paper.validation_status || 'PASSED',
        status: 'distributed',
        questionIds: questionIds,
        distributedAt: new Date(),
        updatedAt: new Date()
      },
      $setOnInsert: { createdAt: new Date() }
    },
    { upsert: true }
  );

  console.log(`Successfully distributed paper ${paper.paper_id} with ${questionIds.length} questions!`);
  await mongoose.disconnect();
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
