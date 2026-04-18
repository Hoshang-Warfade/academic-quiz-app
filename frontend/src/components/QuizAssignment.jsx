import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useGetAvailableStudentsQuery, useAssignStudentsMutation } from '../api/quizApi';
import { X, Users, Check, AlertCircle } from 'lucide-react';

const QuizAssignment = ({ quizId: propQuizId, onClose }) => {
  const { quizId: paramQuizId } = useParams();
  const quizId = propQuizId || paramQuizId;
  const navigate = useNavigate();
  const { data: studentData, isLoading: isLoadingStudents } = useGetAvailableStudentsQuery(quizId, { skip: !quizId });
  const [assignStudents, { isLoading: isAssigning }] = useAssignStudentsMutation();

  const [isPublic, setIsPublic] = useState(true);
  const [selectedStudents, setSelectedStudents] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (studentData) {
      setIsPublic(studentData.is_public ?? true);
      setSelectedStudents(studentData.assigned_to ?? []);
    }
  }, [studentData]);

  const filteredStudents = studentData?.available_students?.filter(s =>
    s.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    s.email.toLowerCase().includes(searchTerm.toLowerCase())
  ) || [];

  const toggleStudent = (studentId) => {
    setSelectedStudents(prev =>
      prev.includes(studentId)
        ? prev.filter(id => id !== studentId)
        : [...prev, studentId]
    );
  };

  const selectAll = () => {
    if (selectedStudents.length === filteredStudents.length) {
      setSelectedStudents([]);
    } else {
      setSelectedStudents(filteredStudents.map(s => s._id));
    }
  };

  const handleSubmit = async () => {
    setError('');
    setSuccess('');

    if (!isPublic && selectedStudents.length === 0) {
      setError('Please select at least one student or make the quiz public');
      return;
    }

    try {
      await assignStudents({
        quizId,
        studentIds: selectedStudents,
        isPublic,
      }).unwrap();

      setSuccess(`Quiz ${isPublic ? 'made public' : `assigned to ${selectedStudents.length} student(s)`}`);
      setTimeout(() => {
        if (onClose) onClose();
        else navigate(-1);
      }, 1500);
    } catch (err) {
      setError(err.data?.detail || 'Failed to assign students');
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-2xl w-full max-h-96 flex flex-col shadow-xl">
        {/* Header */}
        <div className="p-4 border-b border-gray-200 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Users className="w-5 h-5 text-blue-600" />
            <h2 className="text-lg font-bold text-gray-900">Assign Quiz to Students</h2>
          </div>
          {onClose && (
            <button onClick={onClose} className="text-gray-500 hover:text-gray-700">
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {/* Toggle Public/Private */}
          <div className="flex items-center gap-4 pb-4 border-b">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                name="visibility"
                checked={isPublic}
                onChange={() => setIsPublic(true)}
                className="w-4 h-4"
              />
              <span className="text-gray-700">Make Public (All Students)</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                name="visibility"
                checked={!isPublic}
                onChange={() => setIsPublic(false)}
                className="w-4 h-4"
              />
              <span className="text-gray-700">Specific Students</span>
            </label>
          </div>

          {/* Error/Success Messages */}
          {error && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700 text-sm">
              <AlertCircle className="w-4 h-4" />
              {error}
            </div>
          )}
          {success && (
            <div className="p-3 bg-green-50 border border-green-200 rounded-lg flex items-center gap-2 text-green-700 text-sm">
              <Check className="w-4 h-4" />
              {success}
            </div>
          )}

          {/* Student Selection */}
          {!isPublic && (
            <>
              {/* Search & Select All */}
              <div className="space-y-2">
                <input
                  type="text"
                  placeholder="Search students by name or email..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-blue-500"
                />
                <label className="flex items-center gap-2 cursor-pointer p-2 hover:bg-gray-50 rounded">
                  <input
                    type="checkbox"
                    checked={selectedStudents.length === filteredStudents.length && filteredStudents.length > 0}
                    onChange={selectAll}
                    className="w-4 h-4"
                  />
                  <span className="text-sm font-semibold text-gray-700">
                    Select All ({filteredStudents.length})
                  </span>
                </label>
              </div>

              {/* Students List */}
              {isLoadingStudents ? (
                <div className="text-center py-4 text-gray-500">Loading students...</div>
              ) : filteredStudents.length === 0 ? (
                <div className="text-center py-4 text-gray-500 text-sm">No students found</div>
              ) : (
                <div className="space-y-1 border border-gray-200 rounded-md p-2 max-h-48 overflow-y-auto">
                  {filteredStudents.map((student) => (
                    <label key={student._id} className="flex items-center gap-2 cursor-pointer p-2 hover:bg-gray-50 rounded">
                      <input
                        type="checkbox"
                        checked={selectedStudents.includes(student._id)}
                        onChange={() => toggleStudent(student._id)}
                        className="w-4 h-4"
                      />
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-gray-900">{student.name}</div>
                        <div className="text-xs text-gray-500">{student.email}</div>
                      </div>
                    </label>
                  ))}
                </div>
              )}
            </>
          )}

          {/* Summary */}
          {!isPublic && selectedStudents.length > 0 && (
            <div className="p-2 bg-blue-50 border border-blue-200 rounded text-sm text-blue-700">
              <strong>{selectedStudents.length}</strong> student(s) selected
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-gray-200 flex justify-end gap-2">
          {onClose ? (
            <>
              <button
                onClick={onClose}
                className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleSubmit}
                disabled={isAssigning}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
              >
                {isAssigning ? 'Saving...' : 'Save Assignment'}
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => navigate(-1)}
                className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
              >
                Cancel
              </button>
              <button
                onClick={handleSubmit}
                disabled={isAssigning}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
              >
                {isAssigning ? 'Saving...' : 'Save Assignment'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default QuizAssignment;
