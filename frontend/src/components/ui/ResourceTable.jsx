export default function ResourceTable({ rows, columns, onEdit, onDelete, canEdit = () => true, canDelete = () => true, deletingId }) {
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{columns.map((column) => <th key={column.key}>{column.label}</th>)}{onDelete && <th>Actions</th>}</tr></thead>
        <tbody>
          {rows.map((row) => <tr key={row.id}>
            {columns.map((column) => <td key={column.key}>{column.render ? column.render(row) : row[column.key]}</td>)}
            {(onEdit || onDelete) && <td className="action-cell">{onEdit && canEdit(row) && <button className="table-action" onClick={() => onEdit(row)}>Edit</button>}{onDelete && canDelete(row) && <button className="table-action danger-action" onClick={() => onDelete(row)} disabled={deletingId === row.id}>Delete</button>}</td>}
          </tr>)}
        </tbody>
      </table>
    </div>
  );
}
